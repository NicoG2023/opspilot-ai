from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path


def wait_until_ready(
    ready_files: list[Path],
    processes: list[subprocess.Popen[bytes]],
    logs: list[Path],
    timeout: float,
) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if all(path.exists() for path in ready_files):
            return
        if any(process.poll() is not None for process in processes):
            details = "\n".join(path.read_text() for path in logs)
            raise RuntimeError(
                "an integration invocation exited before both databases started:\n"
                f"{details}"
            )
        time.sleep(0.1)
    raise TimeoutError("integration invocations did not reach the overlap gate")


def project_from_log(path: Path) -> str:
    match = re.search(r"^Integration project: (\S+)$", path.read_text(), re.MULTILINE)
    if match is None:
        raise RuntimeError(f"integration project was not reported in {path}")
    return match.group(1)


def run(*args: str, **kwargs: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, check=True, text=True, capture_output=True, **kwargs)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    uv = shutil.which("uv")
    if uv is None:
        raise RuntimeError("uv is required")

    missing_url = subprocess.run(
        [
            "env",
            "-u",
            "OPSPILOT_TEST_DATABASE_URL",
            "DATABASE_URL=postgresql+psycopg://unused:unused@127.0.0.1:1/decoy",
            uv,
            "run",
            "--locked",
            "pytest",
            "-m",
            "integration",
        ],
        cwd=root,
        text=True,
        capture_output=True,
        check=False,
    )
    if missing_url.returncode == 0 or "OPSPILOT_TEST_DATABASE_URL is required" not in (
        missing_url.stdout + missing_url.stderr
    ):
        raise RuntimeError(
            "integration tests did not fail closed without their test URL"
        )

    with tempfile.TemporaryDirectory(
        prefix="opspilot-integration-isolation-"
    ) as temporary:
        temp = Path(temporary)
        bin_dir = temp / "bin"
        bin_dir.mkdir()
        wrapper = bin_dir / "uv"
        wrapper.write_text(
            "#!/bin/sh\n"
            "set -eu\n"
            ': "${OPSPILOT_INTEGRATION_READY:?}"\n'
            ': "${OPSPILOT_INTEGRATION_RELEASE:?}"\n'
            'touch "$OPSPILOT_INTEGRATION_READY"\n'
            'while [ ! -e "$OPSPILOT_INTEGRATION_RELEASE" ]; do sleep 0.1; done\n'
            f'exec "{uv}" "$@"\n'
        )
        wrapper.chmod(0o755)

        worktrees = [temp / "worktree-a", temp / "worktree-b"]
        for worktree in worktrees:
            run("git", "worktree", "add", "--detach", str(worktree), "HEAD", cwd=root)
            for name in ("Makefile", "compose.yaml"):
                shutil.copy2(root / name, worktree / name)

        ready_files = [temp / "ready-a", temp / "ready-b"]
        release_files = [temp / "release-a", temp / "release-b"]
        logs = [temp / "a.log", temp / "b.log"]
        log_handles = [path.open("w+") for path in logs]
        processes: list[subprocess.Popen[bytes]] = []
        environment = os.environ.copy()
        environment["PATH"] = f"{bin_dir}{os.pathsep}{environment['PATH']}"
        environment["OPSPILOT_TEST_DATABASE_URL"] = (
            "postgresql+psycopg://wrong:wrong@127.0.0.1:1/decoy"
        )
        try:
            for index, worktree in enumerate(worktrees):
                invocation_environment = environment | {
                    "OPSPILOT_INTEGRATION_READY": str(ready_files[index]),
                    "OPSPILOT_INTEGRATION_RELEASE": str(release_files[index]),
                }
                processes.append(
                    subprocess.Popen(
                        ["make", "integration"],
                        cwd=worktree,
                        env=invocation_environment,
                        stdout=log_handles[index],
                        stderr=subprocess.STDOUT,
                    )
                )

            wait_until_ready(ready_files, processes, logs, timeout=120)
            projects = [project_from_log(path) for path in logs]
            if projects[0] == projects[1]:
                raise RuntimeError("concurrent invocations reused a Compose project")

            containers = [
                run(
                    "docker",
                    "compose",
                    "--project-name",
                    project,
                    "--profile",
                    "integration",
                    "ps",
                    "-q",
                    "test-db",
                    cwd=worktrees[index],
                ).stdout.strip()
                for index, project in enumerate(projects)
            ]
            if not all(containers) or containers[0] == containers[1]:
                raise RuntimeError(
                    "concurrent invocations did not create separate containers"
                )

            system_ids = [
                run(
                    "docker",
                    "exec",
                    container,
                    "psql",
                    "-U",
                    "opspilot",
                    "-d",
                    "opspilot_test",
                    "-Atqc",
                    "SELECT system_identifier FROM pg_control_system()",
                ).stdout.strip()
                for container in containers
            ]
            if not all(system_ids) or system_ids[0] == system_ids[1]:
                raise RuntimeError(
                    "concurrent invocations did not use distinct databases"
                )

            release_files[0].touch()
            if processes[0].wait(timeout=120) != 0:
                logs[0].seek(0)
                raise RuntimeError(
                    f"first integration invocation failed:\n{logs[0].read()}"
                )
            result = run(
                "docker",
                "exec",
                containers[1],
                "psql",
                "-U",
                "opspilot",
                "-d",
                "opspilot_test",
                "-Atqc",
                "SELECT 1",
            )
            if result.stdout.strip() != "1":
                raise RuntimeError(
                    "cleaning up the first invocation broke the second database"
                )

            release_files[1].touch()
            if processes[1].wait(timeout=120) != 0:
                logs[1].seek(0)
                raise RuntimeError(
                    f"second integration invocation failed:\n{logs[1].read()}"
                )
        finally:
            for release in release_files:
                release.touch()
            for process in processes:
                if process.poll() is None:
                    try:
                        process.wait(timeout=120)
                    except subprocess.TimeoutExpired:
                        process.terminate()
                        process.wait(timeout=10)
            for handle in log_handles:
                handle.close()
            for worktree, log in zip(worktrees, logs, strict=True):
                match = re.search(
                    r"^Integration project: (\S+)$", log.read_text(), re.MULTILINE
                )
                if match is not None:
                    subprocess.run(
                        [
                            "docker",
                            "compose",
                            "--project-name",
                            match.group(1),
                            "--profile",
                            "integration",
                            "down",
                            "--volumes",
                            "--remove-orphans",
                        ],
                        cwd=worktree,
                        check=False,
                        capture_output=True,
                        text=True,
                    )
                subprocess.run(
                    ["git", "worktree", "remove", "--force", str(worktree)],
                    cwd=root,
                    check=False,
                    capture_output=True,
                    text=True,
                )


if __name__ == "__main__":
    main()

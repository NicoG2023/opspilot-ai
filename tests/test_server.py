import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    "missing",
    ["DATABASE_URL", "OPSPILOT_API_TOKEN", "OPSPILOT_SCOPE_ID"],
)
def test_server_requires_local_configuration(missing: str) -> None:
    environment = os.environ | {
        "DATABASE_URL": "postgresql+psycopg://opspilot:opspilot@127.0.0.1:5432/opspilot",
        "OPSPILOT_API_TOKEN": "test-token",
        "OPSPILOT_SCOPE_ID": "test-scope",
    }
    environment.pop(missing)
    root = Path(__file__).resolve().parents[1]

    result = subprocess.run(
        [sys.executable, "-c", "import opspilot.server"],
        cwd=root,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0
    assert f"{missing} is required" in result.stderr

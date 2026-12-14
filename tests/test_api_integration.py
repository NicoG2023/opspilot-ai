import json
import os
import socket
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from opspilot.api import create_app
from opspilot.infrastructure.persistence.incidents import SqlAlchemyIncidentRepository


@pytest.mark.integration
def test_incident_api_creates_and_retrieves_from_postgres(
    incident_repository: SqlAlchemyIncidentRepository,
) -> None:
    database_url = os.environ["OPSPILOT_TEST_DATABASE_URL"]
    engine = create_engine(database_url)

    def database_ready() -> bool:
        with engine.connect() as connection:
            return connection.execute(text("SELECT 1")).scalar_one() == 1

    app = create_app(
        incident_repository,
        bearer_token="integration-test-token",
        scope_id="integration-operator",
        database_ready=database_ready,
    )

    try:
        with TestClient(app) as client:
            headers = {"Authorization": "Bearer integration-test-token"}
            created = client.post(
                "/api/v1/incidents",
                headers=headers,
                json={
                    "title": "HTTP integration outage",
                    "description": "Created through the API against PostgreSQL.",
                    "service": "payments",
                    "environment": "test",
                    "severity": "high",
                },
            )
            assert created.status_code == 201

            fetched = client.get(
                f"/api/v1/incidents/{created.json()['id']}", headers=headers
            )
            assert fetched.status_code == 200
            assert fetched.json()["title"] == "HTTP integration outage"
            assert client.get("/health/ready").status_code == 200
    finally:
        engine.dispose()


@pytest.mark.integration
def test_incident_cleanup_removes_rows(
    incident_repository: SqlAlchemyIncidentRepository,
    clean_incidents: Callable[[], None],
) -> None:
    incident_repository.create_incident(
        title="Cleanup check",
        description="The cleanup integration test inserts this row itself.",
        service="test",
        environment="test",
        severity="low",
        scope_id="integration-test",
    )
    clean_incidents()

    engine = create_engine(os.environ["OPSPILOT_TEST_DATABASE_URL"])
    try:
        with engine.connect() as connection:
            count = connection.execute(
                text("SELECT count(*) FROM incidents")
            ).scalar_one()
        assert count == 0
    finally:
        engine.dispose()


@pytest.mark.integration
def test_local_server_process_serves_incidents(
    incident_repository: SqlAlchemyIncidentRepository,
) -> None:
    with socket.socket() as server_socket:
        server_socket.bind(("127.0.0.1", 0))
        port = server_socket.getsockname()[1]

    root = Path(__file__).resolve().parents[1]
    environment = os.environ | {
        "DATABASE_URL": os.environ["OPSPILOT_TEST_DATABASE_URL"],
        "OPSPILOT_API_TOKEN": "process-test-token",
        "OPSPILOT_SCOPE_ID": "process-test-scope",
    }
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "opspilot.server:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=root,
        env=environment,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    base_url = f"http://127.0.0.1:{port}"

    try:
        deadline = time.monotonic() + 15
        while True:
            if process.poll() is not None:
                output, _ = process.communicate()
                pytest.fail(f"local API process exited before startup:\n{output}")
            try:
                with urlopen(f"{base_url}/health", timeout=1) as response:
                    assert response.status == 200
                    break
            except URLError:
                if time.monotonic() >= deadline:
                    pytest.fail("local API process did not become ready")
                time.sleep(0.1)

        with urlopen(f"{base_url}/health/ready", timeout=2) as response:
            assert response.status == 200
            assert json.load(response) == {"status": "ready"}

        payload = json.dumps(
            {
                "title": "Process HTTP outage",
                "description": "Created by the real local server process.",
                "service": "payments",
                "environment": "test",
                "severity": "high",
            }
        ).encode()
        request = Request(
            f"{base_url}/api/v1/incidents",
            data=payload,
            headers={
                "Authorization": "Bearer process-test-token",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urlopen(request, timeout=2) as response:
            assert response.status == 201
            created = json.load(response)

        request = Request(
            f"{base_url}/api/v1/incidents/{created['id']}",
            headers={"Authorization": "Bearer process-test-token"},
        )
        with urlopen(request, timeout=2) as response:
            assert response.status == 200
            assert json.load(response)["title"] == "Process HTTP outage"
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            process.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()

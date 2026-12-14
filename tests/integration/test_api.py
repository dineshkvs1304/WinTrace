from fastapi.testclient import TestClient

from wintrace.api.app import create_app
from wintrace.collectors.models import TelemetrySnapshot
from wintrace.storage.store import TelemetryStore


def test_root(store: TelemetryStore) -> None:
    with TestClient(create_app(store, collect_background=False)) as client:
        response = client.get("/")

        assert response.status_code == 200
        assert response.json()["application"] == "WinTrace"


def test_health(store: TelemetryStore) -> None:
    with TestClient(create_app(store, collect_background=False)) as client:
        response = client.get("/api/health")

        assert response.status_code == 200
        assert response.json()["collection_enabled"] is False
        assert response.json()["database"]["schema_version"] >= 1


def test_missing_telemetry(store: TelemetryStore) -> None:
    with TestClient(create_app(store, collect_background=False)) as client:
        response = client.get("/api/system/latest")

        assert response.status_code == 404


def test_latest_telemetry(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    store.system.insert(telemetry_snapshot)

    with TestClient(create_app(store, collect_background=False)) as client:
        response = client.get("/api/system/latest")

        assert response.status_code == 200

        assert (
            response.json()["cpu"]["utilization_percent"]
            == telemetry_snapshot.cpu.utilization_percent
        )


def test_system_history(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    store.system.insert(telemetry_snapshot)

    with TestClient(create_app(store, collect_background=False)) as client:
        response = client.get("/api/system/history?hours=1")

        assert response.status_code == 200
        assert len(response.json()) == 1


def test_invalid_query(store: TelemetryStore) -> None:
    with TestClient(create_app(store, collect_background=False)) as client:
        assert client.get("/api/system/history?hours=0").status_code == 422

        assert client.get("/api/processes?metric=invalid").status_code == 422


def test_empty_events(store: TelemetryStore) -> None:
    with TestClient(create_app(store, collect_background=False)) as client:
        response = client.get("/api/events")

        assert response.status_code == 200
        assert response.json() == []


def test_recommendations(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    store.system.insert(telemetry_snapshot)

    with TestClient(create_app(store, collect_background=False)) as client:
        response = client.get("/api/recommendations")

        assert response.status_code == 200
        assert "recommendations" in response.json()


def test_insufficient_analytics(
    store: TelemetryStore,
) -> None:
    with TestClient(create_app(store, collect_background=False)) as client:
        response = client.get("/api/analytics")

        assert response.status_code == 409


def test_openapi_schema(store: TelemetryStore) -> None:
    with TestClient(create_app(store, collect_background=False)) as client:
        response = client.get("/openapi.json")

        assert response.status_code == 200

        paths = response.json()["paths"]

        assert "/api/system/latest" in paths
        assert "/api/diagnostics" in paths
        assert "/api/analytics" in paths
        assert "/api/recommendations" in paths


def test_dashboard_page(store: TelemetryStore) -> None:
    with TestClient(create_app(store, collect_background=False)) as client:
        response = client.get("/dashboard")

        assert response.status_code == 200
        assert "WinTrace" in response.text
        assert "text/html" in response.headers["content-type"]


def test_dashboard_stylesheet(store: TelemetryStore) -> None:
    with TestClient(create_app(store, collect_background=False)) as client:
        response = client.get("/static/css/dashboard.css")

        assert response.status_code == 200
        assert "text/css" in response.headers["content-type"]


def test_dashboard_javascript(store: TelemetryStore) -> None:
    with TestClient(create_app(store, collect_background=False)) as client:
        response = client.get("/static/js/dashboard.js")

        assert response.status_code == 200
        assert "loadOverview" in response.text


def test_untrusted_host(store: TelemetryStore) -> None:
    with TestClient(create_app(store, collect_background=False)) as client:
        response = client.get(
            "/api/health",
            headers={"Host": "untrusted.example"},
        )

        assert response.status_code == 400


def test_health_without_telemetry(store: TelemetryStore) -> None:
    with TestClient(create_app(store, collect_background=False)) as client:
        response = client.get("/api/health")

        assert response.status_code == 200
        assert response.json()["telemetry_fresh"] is False
        assert response.json()["telemetry_age_seconds"] is None


def test_health_with_stale_telemetry(
    store: TelemetryStore,
    telemetry_snapshot: TelemetrySnapshot,
) -> None:
    from datetime import UTC, datetime, timedelta

    telemetry_snapshot.timestamp = datetime.now(UTC) - timedelta(minutes=5)

    store.system.insert(telemetry_snapshot)

    with TestClient(create_app(store, collect_background=False)) as client:
        response = client.get("/api/health")

        assert response.status_code == 200
        assert response.json()["telemetry_fresh"] is False
        assert response.json()["telemetry_age_seconds"] >= 300


def test_database_failure(
    store: TelemetryStore,
    monkeypatch,
) -> None:
    import sqlite3

    def unavailable():
        raise sqlite3.OperationalError("Simulated database failure")

    monkeypatch.setattr(store.system, "latest", unavailable)

    with TestClient(create_app(store, collect_background=False)) as client:
        response = client.get("/api/system/latest")

        assert response.status_code == 503
        assert response.json()["detail"] == ("Telemetry database is temporarily unavailable.")
        assert "Simulated database failure" not in response.text

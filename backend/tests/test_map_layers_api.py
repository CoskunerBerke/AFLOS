"""Integration tests for GIS Map Layers API & OpenAPI Docs (US-03 & API Docs)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.db.seeds import seed_database, seed_uuid
from app.db.session import create_db_engine, create_session_factory, init_db
from app.main import create_app


@pytest.fixture()
def map_client(tmp_path: Path) -> Iterator[TestClient]:
    """FastAPI TestClient backed by a seeded SQLite file database."""
    db_path = tmp_path / "aflos_map_api.db"
    engine = create_db_engine(f"sqlite:///{db_path}")
    init_db(engine)
    factory = create_session_factory(engine)
    with factory() as session:
        seed_database(session)
    app = create_app(session_factory=factory)
    with TestClient(app) as client:
        yield client
    engine.dispose()


def test_map_layers_returns_valid_geojson_feature_collection(
    map_client: TestClient,
) -> None:
    """GET /api/v1/map/layers returns RFC 7946 GeoJSON with active requests, warehouses, and zones."""
    resp = map_client.get("/api/v1/map/layers")
    assert resp.status_code == 200, resp.text
    payload = resp.json()

    assert payload["type"] == "FeatureCollection"
    assert payload["privacy_blurred"] is False

    summary = payload["summary"]
    # Out of 20 seeded requests, 2 are DELIVERED (#7 and #17) -> 18 active requests
    assert summary["active_requests_count"] == 18
    assert summary["warehouses_count"] == 5
    assert summary["active_zones_count"] == 5
    assert summary["total_warehouse_capacity_m3"] == 2900.0
    assert summary["total_warehouse_used_m3"] == 975.0

    features = payload["features"]
    assert len(features) == 18 + 5 + 5

    req_features = [
        f for f in features if f["properties"]["layer_type"] == "aid_request"
    ]
    wh_features = [
        f for f in features if f["properties"]["layer_type"] == "warehouse"
    ]
    zone_features = [
        f for f in features if f["properties"]["layer_type"] == "aid_zone"
    ]
    assert len(req_features) == 18
    assert len(wh_features) == 5
    assert len(zone_features) == 5

    # Verify GeoJSON [longitude, latitude] ordering & marker color presence
    sample_req = req_features[0]
    lon, lat = sample_req["geometry"]["coordinates"]
    assert 25.0 <= lon <= 45.0
    assert 35.0 <= lat <= 43.0
    assert sample_req["properties"]["marker_color"] in {
        "red",
        "orange",
        "yellow",
        "green",
    }
    assert sample_req["properties"]["lifecycle_state"] != "DELIVERED"

    # Verify warehouse capacity & occupancy fields
    sample_wh = wh_features[0]["properties"]
    assert sample_wh["max_capacity_m3"] > 0
    assert 0.0 <= sample_wh["occupancy_percent"] <= 100.0
    assert isinstance(sample_wh["categories_available"], list)


def test_map_layers_filtering_and_privacy_blur(map_client: TestClient) -> None:
    """Layer selection, category/zone/priority filters, and KVKK coordinate blur work accurately."""
    hatay_zone_id = str(seed_uuid("zone:hatay"))
    resp = map_client.get(
        "/api/v1/map/layers",
        params={
            "layers": "requests,warehouses",
            "zone_id": hatay_zone_id,
            "category": "MEDICAL",
            "min_priority": 70,
            "privacy_blur": "true",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["privacy_blurred"] is True

    layer_types = {f["properties"]["layer_type"] for f in data["features"]}
    assert "aid_zone" not in layer_types

    for feat in data["features"]:
        if feat["properties"]["layer_type"] == "aid_request":
            assert feat["properties"]["category"] == "MEDICAL"
            assert feat["properties"]["priority_score"] >= 70
            assert feat["properties"]["zone_id"] == hatay_zone_id


def test_map_layers_rejects_unknown_layer_or_category(map_client: TestClient) -> None:
    """Invalid layer names or categories return 400 ErrorEnvelope."""
    bad_layer = map_client.get("/api/v1/map/layers?layers=satellites")
    assert bad_layer.status_code == 400
    assert bad_layer.json()["error"]["code"] == "ERR_INVALID_MAP_LAYER"

    bad_cat = map_client.get("/api/v1/map/layers?category=UNKNOWN")
    assert bad_cat.status_code == 400
    assert bad_cat.json()["error"]["code"] == "ERR_INVALID_CATEGORY"


def test_health_and_swagger_openapi_documentation_endpoints(
    map_client: TestClient,
) -> None:
    """Verify /health, /openapi.json, and /docs Swagger UI serve up-to-date Sprint 3 specs."""
    health = map_client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["version"] == "0.3.0-mvp"

    openapi = map_client.get("/openapi.json")
    assert openapi.status_code == 200
    schema = openapi.json()
    assert schema["info"]["version"] == "0.3.0-mvp"
    assert "/api/v1/requests" in schema["paths"]
    assert "/api/v1/requests/track/{tracking_code}" in schema["paths"]
    assert "/api/v1/map/layers" in schema["paths"]

    docs_html = map_client.get("/docs")
    assert docs_html.status_code == 200
    assert "swagger-ui" in docs_html.text.lower()

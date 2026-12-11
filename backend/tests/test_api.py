from app.schemas import AnalysisResponse
from app.main import get_signal_processor
from app.services.signal_processing import ProcessingInput
from app.services.signal_processing import (
    AlertDecision,
    ProcessorOutput,
    persist_analysis,
)
from models.entities import Alert, VibrationBatch


def batch_payload(**overrides):
    payload = {
        "device_id": "ESP32_VIRTUAL_01",
        "sensor": "ADXL345_Mock",
        "session_id": "SESSION_API_TEST",
        "sequence": 1,
        "timestamp": 12345,
        "sampling_rate_hz": 50,
        "bridge_state": "HEALTHY",
        "source": "simulation",
        "readings": [
            {"x": 0.1, "y": -0.2, "z": 1.0},
            {"x": 0.2, "y": -0.1, "z": 1.1},
            {"x": 0.0, "y": 0.0, "z": 0.9},
            {"x": -0.1, "y": 0.1, "z": 1.0},
            {"x": 0.05, "y": 0.03, "z": 0.98},
        ],
    }
    payload.update(overrides)
    return payload


def create_batch(client, **overrides):
    response = client.post("/api/batches", json=batch_payload(**overrides))
    assert response.status_code == 201, response.text
    return response.json()


def test_session_listing_matches_frontend_array_contract(client):
    create_batch(client)

    response = client.get("/api/sessions")
    assert response.status_code == 200
    sessions = response.json()
    assert isinstance(sessions, list)
    assert sessions[0]["id"] == "SESSION_API_TEST"
    assert sessions[0]["source"] == "simulation"
    assert "condition" in sessions[0]
    assert sessions[0]["condition"] is None
    assert sessions[0]["label"] == "Session SESSION_API_TEST"
    assert "started" in sessions[0]
    assert {"id", "source", "condition", "label", "started"} <= sessions[0].keys()


def test_batch_endpoint_returns_same_identity_for_duplicate_delivery(client):
    first = create_batch(client)
    duplicate = client.post("/api/batches", json=batch_payload())

    assert duplicate.status_code == 200
    assert duplicate.json()["duplicate"] is True
    assert duplicate.json()["batchId"] == first["batchId"]


def test_session_scoped_sensor_and_vibration_contracts(client):
    create_batch(client)

    sensors = client.get("/api/sessions/SESSION_API_TEST/sensors")
    assert sensors.status_code == 200
    sensor = sensors.json()[0]
    assert sensor["id"] == "ADXL345_Mock"
    assert sensor["status"] == "online"
    assert sensor["sampleRateHz"] == 50
    assert sensor["position"] is None
    assert sensor["regionEvidence"] is False
    assert {
        "id", "position", "status", "statusDetail", "sampleRateHz",
        "effectiveSampleRateHz", "sampleRateKind",
        "lastSeen", "region", "regionEvidence",
    } == sensor.keys()

    vibration = client.get(
        "/api/sessions/SESSION_API_TEST/vibration?sensor=ADXL345_Mock"
    )
    assert vibration.status_code == 200
    series = vibration.json()
    assert series["sensorId"] == "ADXL345_Mock"
    assert series["samples"] == [0.1, 0.2, 0.0, -0.1, 0.05]
    assert series["sampleRateHz"] == 50
    assert series["axis"] == "x"
    assert series["unit"] == "unknown"
    assert {
        "sensorId", "samples", "sampleRateHz", "unit", "axis",
        "source", "axisOrientation", "bootId",
        "sampleTimestampsUs", "effectiveSamplingRateHz", "droppedSamples",
        "batchId", "receivedAt", "deviceTimestampMs", "sequence",
    } == series.keys()


def test_session_analysis_reports_absence_without_fabricated_metrics(client):
    create_batch(client)
    response = client.get("/api/sessions/SESSION_API_TEST/analysis")
    assert response.status_code == 200
    analysis = response.json()
    assert analysis["state"] == "insufficient"
    assert analysis["dominantHz"] is None
    assert analysis["baselineHz"] is None
    assert "No completed" in analysis["reason"]
    assert {
        "state", "reason", "channelsUsed", "channelsTotal",
        "dominantHz", "baselineHz", "shiftPct", "localization",
    } == analysis.keys()


def test_persisted_analysis_and_alert_are_exposed(client, db_session):
    create_batch(client)
    batch = (
        db_session.query(VibrationBatch)
        .filter(VibrationBatch.session_id == "SESSION_API_TEST")
        .one()
    )
    output = ProcessorOutput(
        analysis_type="test_fixture",
        analysis=AnalysisResponse(
            state="potential",
            reason="Result supplied by a test processor.",
            channelsUsed=1,
            channelsTotal=1,
            dominantHz=8.5,
            baselineHz=10.0,
            shiftPct=-15.0,
            localization={"supported": False, "region": None, "note": "Not supported."},
        ),
        alert_required=True,
        alert=AlertDecision(
            kind="structural",
            severity="warning",
            title="Potential anomaly",
            detail="Test rule explicitly requested an alert.",
        ),
    )
    persist_analysis(db_session, batch, output)

    analysis = client.get("/api/sessions/SESSION_API_TEST/analysis")
    assert analysis.status_code == 200
    assert analysis.json()["dominantHz"] == 8.5

    alerts = client.get("/api/sessions/SESSION_API_TEST/alerts")
    assert alerts.status_code == 200
    assert len(alerts.json()) == 1
    alert = alerts.json()[0]
    assert alert["id"] == "1"
    assert alert["kind"] == "structural"
    assert alert["severity"] == "warning"
    assert alert["title"] == "Potential anomaly"
    assert alert["detail"] == "Test rule explicitly requested an alert."
    assert alert["time"]


def test_alert_is_not_created_without_explicit_processor_decision(client, db_session):
    create_batch(client)
    batch = (
        db_session.query(VibrationBatch)
        .filter(VibrationBatch.session_id == "SESSION_API_TEST")
        .one()
    )
    output = ProcessorOutput(
        analysis_type="test_fixture",
        analysis=AnalysisResponse(
            state="normal",
            reason="Test processor reports no alert.",
            channelsUsed=1,
            channelsTotal=1,
            dominantHz=None,
            baselineHz=None,
            shiftPct=None,
            localization={"supported": False, "region": None, "note": "Not supported."},
        ),
    )
    persist_analysis(db_session, batch, output)
    assert db_session.query(Alert).count() == 0


def test_unknown_session_returns_not_found(client):
    assert client.get("/api/sessions/unknown/sensors").status_code == 404
    assert client.get("/api/sessions/unknown/analysis").status_code == 404
    assert client.get("/api/sessions/unknown/alerts").status_code == 404
    assert client.get(
        "/api/sessions/unknown/vibration?sensor=missing"
    ).status_code == 404


def test_batch_processing_is_honest_about_current_pipeline_limits(client):
    first = create_batch(client)
    too_small = client.post(f"/api/batches/{first['batchId']}/process")
    assert too_small.status_code == 422

    samples = [{"x": index / 10, "y": 0.0, "z": 1.0} for index in range(16)]
    large = create_batch(
        client,
        session_id="SESSION_LARGE",
        sequence=1,
        timestamp=99999,
        readings=samples,
    )
    blocked = client.post(f"/api/batches/{large['batchId']}/process")
    assert blocked.status_code == 200
    blocked_json = blocked.json()
    assert blocked_json["state"] == "insufficient"
    assert "baseline" in blocked_json["reason"].lower()


def test_processing_boundary_passes_metadata_and_persists_provider_output(
    client,
    db_session,
):
    samples = [{"x": index / 10, "y": -0.1, "z": 1.0} for index in range(16)]
    created = create_batch(
        client,
        session_id="SESSION_PROCESSOR",
        sequence=1,
        timestamp=30000,
        readings=samples,
    )

    class TestProcessor:
        received = None

        def analyze(self, data: ProcessingInput) -> ProcessorOutput:
            self.received = data
            return ProcessorOutput(
                analysis_type="test-injected-processor",
                analysis=AnalysisResponse(
                    state="normal",
                    reason="Injected processor result.",
                    channelsUsed=1,
                    channelsTotal=1,
                    dominantHz=12.0,
                    baselineHz=None,
                    shiftPct=None,
                    localization={
                        "supported": False,
                        "region": None,
                        "note": "No localization from this processor.",
                    },
                ),
            )

    processor = TestProcessor()
    from app.main import app

    app.dependency_overrides[get_signal_processor] = lambda: processor
    try:
        response = client.post(
            f"/api/batches/{created['batchId']}/process?axis=z"
        )
    finally:
        app.dependency_overrides.pop(get_signal_processor, None)

    assert response.status_code == 200
    assert response.json()["dominantHz"] == 12.0
    persisted = client.get("/api/sessions/SESSION_PROCESSOR/analysis")
    assert persisted.status_code == 200
    assert persisted.json()["dominantHz"] == 12.0
    assert processor.received.source == "simulation"
    assert processor.received.sampling_rate_hz == 50
    assert processor.received.axis == "z"
    assert processor.received.unit is None
    assert processor.received.samples == [1.0] * 16

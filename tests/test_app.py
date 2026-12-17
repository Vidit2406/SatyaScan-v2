import io

from fastapi.testclient import TestClient
from PIL import Image

from app import app

client = TestClient(app)


def _create_dummy_jpeg() -> bytes:
    img = Image.new("RGB", (224, 224), color=(120, 140, 160))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["model"] == "EfficientNet-B0"
    assert "device" in data


def test_predict_valid_image():
    image_bytes = _create_dummy_jpeg()
    response = client.post(
        "/predict_v2",
        files={"file": ("test.jpg", image_bytes, "image/jpeg")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["label"] in {"REAL", "FAKE"}
    assert 0.0 <= data["confidence"] <= 100.0
    assert "reason" in data
    if data["label"] == "FAKE":
        assert isinstance(data["heatmap"], str) and len(data["heatmap"]) > 0


def test_predict_invalid_file_returns_400():
    response = client.post(
        "/predict_v2",
        files={"file": ("corrupt.jpg", b"not-a-valid-image", "image/jpeg")},
    )
    assert response.status_code == 400
    assert "detail" in response.json()
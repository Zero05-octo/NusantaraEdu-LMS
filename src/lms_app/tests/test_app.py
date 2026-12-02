import io
import pytest
from app import app

@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client

def test_home(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"NusantaraEdu" in res.data

def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "healthy"

def test_create_submission(client):
    res = client.post("/api/submissions", json={
        "student_name": "Budi LKS",
        "student_email": "budi@lks.id",
        "module_code": "AWS-IAAS-101",
        "score_pct": 95
    })
    assert res.status_code == 201
    assert res.get_json()["grade_status"] == "PASSED"

def test_get_submissions(client):
    res = client.get("/api/submissions")
    assert res.status_code == 200
    assert len(res.get_json()["submissions"]) >= 2

def test_create_submission_missing_fields(client):
    res = client.post("/api/submissions", json={"student_name": ""})
    assert res.status_code == 400

def test_create_submission_with_file_and_review_status(client):
    data = {
        "student_name": "Siti LKS",
        "student_email": "siti@lks.id",
        "module_code": "AWS-IAAS-102",
        "score_pct": "60",
        "file": (io.BytesIO(b"hello lks"), "tugas.txt"),
    }
    res = client.post("/api/submissions", data=data, content_type="multipart/form-data")
    assert res.status_code == 201
    body = res.get_json()
    assert body["grade_status"] == "NEEDS_REVIEW"
    assert body["artifact_filename"]

    dl = client.get(f"/efs/{body['artifact_filename']}")
    assert dl.status_code == 200

def test_efs_file_not_found(client):
    res = client.get("/efs/nonexistent-file-xyz.txt")
    assert res.status_code == 404

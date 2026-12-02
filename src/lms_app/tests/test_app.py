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

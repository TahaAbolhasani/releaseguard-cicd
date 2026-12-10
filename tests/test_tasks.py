import pytest
import run


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "DATABASE", str(tmp_path / "test.db"))
    run.init_db()
    return run.app.test_client()


def test_create_task(client):
    response = client.post("/api/tasks", json={
        "title": "Test Jenkins pipeline",
        "priority": "high"
    })
    assert response.status_code == 201


def test_invalid_task(client):
    response = client.post("/api/tasks", json={"title": ""})
    assert response.status_code == 400


def test_task_lifecycle(client):
    response = client.post("/api/tasks", json={
        "title": "Deploy application"
    })
    task_id = response.json["id"]

    response = client.patch(
        f"/api/tasks/{task_id}", json={"status": "done"}
    )
    assert response.status_code == 200

    tasks = client.get("/api/tasks").json
    assert tasks[0]["status"] == "done"

    response = client.delete(f"/api/tasks/{task_id}")
    assert response.status_code == 200
    assert client.get("/api/tasks").json == []

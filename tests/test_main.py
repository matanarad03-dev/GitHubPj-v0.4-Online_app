import pytest  # Import pytest for fixtures and test discovery
import os  # Import os, kept for parity with data file path handling
from fastapi.testclient import TestClient  # Import FastAPI's test client for making requests in tests


@pytest.fixture(autouse=True)  # Apply this fixture automatically to every test in this file
def isolated_data_file(tmp_path, monkeypatch):  # Define a fixture that isolates the JSON data file per test
    """Each test gets its own temporary tasks.json so tests don't interfere."""  # Explain the fixture purpose
    import app.main as main_module  # Import the main module so its DATA_FILE can be patched
    data_file = str(tmp_path / "tasks.json")  # Build a temporary file path unique to this test
    monkeypatch.setattr(main_module, "DATA_FILE", data_file)  # Point the app at the temporary data file
    yield  # Hand control back to the test, then clean up automatically after


from app.main import app  # Import the FastAPI application under test

client = TestClient(app)  # Create a test client bound to the application


# --- Test 1: Root endpoint ---
def test_root():  # Verify the landing page is served correctly
    response = client.get("/")  # Request the root path
    assert response.status_code == 200  # Expect a successful response
    assert "text/html" in response.headers["content-type"]  # Expect an HTML content type
    assert "Task Manager" in response.text  # Expect the page to mention Task Manager


# --- Test 2: Health check ---
def test_health():  # Verify the health endpoint reports ok
    response = client.get("/health")  # Request the health endpoint
    assert response.status_code == 200  # Expect a successful response
    assert response.json()["status"] == "ok"  # Expect the status field to be ok


# --- Test 3: Get tasks - empty list ---
def test_get_tasks_empty():  # Verify a fresh data file starts with no tasks
    response = client.get("/tasks")  # Request the tasks collection
    assert response.status_code == 200  # Expect a successful response
    assert response.json() == []  # Expect an empty list before any task is created


# --- Test 4: Create a task ---
def test_create_task():  # Verify a task can be created
    payload = {"title": "Write report", "description": "Finish the report", "status": "pending", "priority": "high"}  # Sample task payload
    response = client.post("/tasks", json=payload)  # Send the create request
    assert response.status_code == 201  # Expect a created status
    data = response.json()  # Parse the response body
    assert data["title"] == "Write report"  # Expect the title to match the payload
    assert data["status"] == "pending"  # Expect the status to match the payload
    assert data["priority"] == "high"  # Expect the priority to match the payload
    assert "id" in data  # Expect the server to assign an id


# --- Test 5: Get tasks - returns created task ---
def test_get_tasks_after_create():  # Verify a created task appears in the list
    client.post("/tasks", json={"title": "Buy milk", "description": "", "status": "pending", "priority": "low"})  # Create a task
    response = client.get("/tasks")  # Request the tasks collection
    assert response.status_code == 200  # Expect a successful response
    assert len(response.json()) == 1  # Expect exactly one task to exist
    assert response.json()[0]["title"] == "Buy milk"  # Expect the stored task title to match


# --- Test 6: Get task by ID ---
def test_get_task_by_id():  # Verify a single task can be fetched by its id
    create_resp = client.post("/tasks", json={"title": "Call client", "description": "", "status": "pending", "priority": "medium"})  # Create a task
    task_id = create_resp.json()["id"]  # Extract the new task id
    response = client.get(f"/tasks/{task_id}")  # Request the task by id
    assert response.status_code == 200  # Expect a successful response
    assert response.json()["title"] == "Call client"  # Expect the returned title to match


# --- Test 7: Get task by ID - not found ---
def test_get_task_not_found():  # Verify requesting a missing task returns 404
    response = client.get("/tasks/999")  # Request a task id that does not exist
    assert response.status_code == 404  # Expect a not found response


# --- Test 8: Update a task ---
def test_update_task():  # Verify a task can be updated
    create_resp = client.post("/tasks", json={"title": "Draft email", "description": "", "status": "pending", "priority": "low"})  # Create a task
    task_id = create_resp.json()["id"]  # Extract the new task id
    update_payload = {"title": "Draft email", "description": "Send to team", "status": "done", "priority": "low"}  # Updated task payload
    response = client.put(f"/tasks/{task_id}", json=update_payload)  # Send the update request
    assert response.status_code == 200  # Expect a successful response
    assert response.json()["status"] == "done"  # Expect the status to reflect the update
    assert response.json()["description"] == "Send to team"  # Expect the description to reflect the update


# --- Test 9: Delete a task ---
def test_delete_task():  # Verify a task can be deleted
    create_resp = client.post("/tasks", json={"title": "Temp task", "description": "", "status": "pending", "priority": "low"})  # Create a task
    task_id = create_resp.json()["id"]  # Extract the new task id
    delete_resp = client.delete(f"/tasks/{task_id}")  # Send the delete request
    assert delete_resp.status_code == 200  # Expect a successful response
    assert delete_resp.json()["message"] == "Task deleted"  # Expect the confirmation message
    get_resp = client.get(f"/tasks/{task_id}")  # Try to fetch the deleted task
    assert get_resp.status_code == 404  # Expect the task to no longer exist


# --- Test 10: Filter tasks by status ---
def test_filter_tasks_by_status():  # Verify tasks can be filtered by a status query parameter
    client.post("/tasks", json={"title": "Task A", "description": "", "status": "pending", "priority": "low"})  # Create a pending task
    client.post("/tasks", json={"title": "Task B", "description": "", "status": "done", "priority": "low"})  # Create a done task
    response = client.get("/tasks", params={"status": "done"})  # Request only the done tasks
    assert response.status_code == 200  # Expect a successful response
    assert len(response.json()) == 1  # Expect only the one done task
    assert response.json()[0]["title"] == "Task B"  # Expect the returned task to be the done one

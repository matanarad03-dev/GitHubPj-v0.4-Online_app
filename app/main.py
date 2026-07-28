from fastapi import FastAPI, HTTPException  # Import FastAPI app class and HTTP error helper
from fastapi.responses import HTMLResponse  # Import HTML response type for serving the landing page
from pydantic import BaseModel  # Import BaseModel for request/response data validation
from pathlib import Path  # Import Path for building the landing page file path
import json  # Import json for reading/writing the tasks data file
import os  # Import os for checking whether the data file exists

app = FastAPI(title="Task Manager")  # Create the FastAPI application instance with a title

DATA_FILE = "tasks.json"  # Path to the JSON file used to persist tasks in this lightweight version


def load_tasks() -> list:  # Define a helper that loads all tasks from the JSON file
    if not os.path.exists(DATA_FILE):  # Check whether the data file exists yet
        return []  # Return an empty list when there is no data file
    with open(DATA_FILE, "r") as f:  # Open the data file for reading
        return json.load(f)  # Parse and return the JSON content as a Python list


def save_tasks(tasks: list):  # Define a helper that writes the full task list back to disk
    with open(DATA_FILE, "w") as f:  # Open the data file for writing
        json.dump(tasks, f, indent=2)  # Serialize the task list to JSON with readable indentation


class Task(BaseModel):  # Define the request/response schema for a task
    title: str  # The short title of the task
    description: str = ""  # An optional longer description of the task
    status: str = "pending"  # The task status: pending, in_progress, or done
    priority: str = "medium"  # The task priority: low, medium, or high


@app.get("/", response_class=HTMLResponse)  # Register the root route to serve HTML
def root():  # Handler that returns the landing page
    html_file = Path(__file__).with_name("landing_page.html")  # Resolve the landing page path next to this file
    return html_file.read_text(encoding="utf-8")  # Read and return the landing page content


@app.get("/health")  # Register a simple health check route
def health():  # Handler that reports service health
    return {"status": "ok"}  # Return a static ok status for this lightweight version


@app.get("/tasks")  # Register the route that lists tasks
def get_tasks(status: str | None = None):  # Handler accepting an optional status filter query param
    tasks = load_tasks()  # Load all tasks from the data file
    if status:  # Check whether the caller requested filtering by status
        tasks = [t for t in tasks if t["status"] == status]  # Keep only tasks matching the requested status
    return tasks  # Return the (optionally filtered) task list


@app.get("/tasks/{task_id}")  # Register the route that fetches a single task
def get_task(task_id: int):  # Handler that returns one task by id
    tasks = load_tasks()  # Load all tasks from the data file
    for t in tasks:  # Iterate over every stored task
        if t["id"] == task_id:  # Check whether this task matches the requested id
            return t  # Return the matching task
    raise HTTPException(status_code=404, detail="Task not found")  # Signal that no task matched the id


@app.post("/tasks", status_code=201)  # Register the route that creates a task
def create_task(task: Task):  # Handler that accepts a new task payload
    tasks = load_tasks()  # Load the current task list
    new_id = max((t["id"] for t in tasks), default=0) + 1  # Compute the next available task id
    new_task = {"id": new_id, **task.model_dump()}  # Build the new task record with its id
    tasks.append(new_task)  # Append the new task to the list
    save_tasks(tasks)  # Persist the updated task list to disk
    return new_task  # Return the newly created task


@app.put("/tasks/{task_id}")  # Register the route that updates a task
def update_task(task_id: int, task: Task):  # Handler that replaces an existing task
    tasks = load_tasks()  # Load the current task list
    for i, t in enumerate(tasks):  # Iterate with index over every stored task
        if t["id"] == task_id:  # Check whether this task matches the requested id
            tasks[i] = {"id": task_id, **task.model_dump()}  # Replace the task fields, keeping the same id
            save_tasks(tasks)  # Persist the updated task list to disk
            return tasks[i]  # Return the updated task
    raise HTTPException(status_code=404, detail="Task not found")  # Signal that no task matched the id


@app.delete("/tasks/{task_id}")  # Register the route that deletes a task
def delete_task(task_id: int):  # Handler that removes a task by id
    tasks = load_tasks()  # Load the current task list
    for i, t in enumerate(tasks):  # Iterate with index over every stored task
        if t["id"] == task_id:  # Check whether this task matches the requested id
            deleted = tasks.pop(i)  # Remove the matching task from the list
            save_tasks(tasks)  # Persist the updated task list to disk
            return {"message": "Task deleted", "task": deleted}  # Confirm deletion and echo the removed task
    raise HTTPException(status_code=404, detail="Task not found")  # Signal that no task matched the id

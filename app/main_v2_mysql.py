from fastapi import FastAPI, HTTPException  # Import FastAPI app class and HTTP error helper
from fastapi.responses import HTMLResponse  # Import HTML response type for serving the landing page
from pydantic import BaseModel  # Import BaseModel for request/response data validation
from pathlib import Path  # Import Path for building the landing page file path
import mysql.connector  # Import the MySQL client driver used to talk to the database
import os  # Import os for reading database connection settings from the environment

app = FastAPI(title="Task Manager v2 - MySQL")  # Create the FastAPI application instance with a title

DB_CONFIG = {  # Define the MySQL connection settings, overridable via environment variables
    "host": os.environ.get("DB_HOST", "localhost"),  # Database host, defaults to localhost
    "user": os.environ.get("DB_USER", "root"),  # Database user, defaults to root
    "password": os.environ.get("DB_PASSWORD", ""),  # Database password, defaults to empty
    "database": os.environ.get("DB_NAME", "task_manager"),  # Database schema name, defaults to task_manager
}


def get_connection():  # Define a helper that opens a new MySQL connection
    return mysql.connector.connect(**DB_CONFIG)  # Connect using the configured credentials


class Task(BaseModel):  # Define the request/response schema for a task
    title: str  # The short title of the task
    description: str = ""  # An optional longer description of the task
    status: str = "pending"  # The task status: pending, in_progress, or done
    priority: str = "medium"  # The task priority: low, medium, or high


@app.get("/", response_class=HTMLResponse)  # Register the root route to serve HTML
def root():  # Handler that returns the landing page
    html_file = Path(__file__).with_name("landing_page.html")  # Resolve the landing page path next to this file
    return html_file.read_text(encoding="utf-8")  # Read and return the landing page content


@app.get("/health")  # Register a health check route that verifies DB connectivity
def health():  # Handler that reports service and database health
    try:  # Attempt to open and close a database connection
        conn = get_connection()  # Open a new connection to MySQL
        conn.close()  # Close the connection immediately, we only needed to test it
        return {"status": "ok", "db": "connected"}  # Report success when the connection worked
    except Exception as e:  # Catch any connection failure
        raise HTTPException(status_code=500, detail=f"DB connection failed: {str(e)}")  # Report the failure with details


@app.get("/tasks")  # Register the route that lists tasks
def get_tasks(status: str | None = None):  # Handler accepting an optional status filter query param
    conn = get_connection()  # Open a database connection
    cursor = conn.cursor(dictionary=True)  # Open a cursor that returns rows as dictionaries
    if status:  # Check whether the caller requested filtering by status
        cursor.execute("SELECT * FROM tasks WHERE status = %s", (status,))  # Query only matching tasks
    else:  # Otherwise return every task
        cursor.execute("SELECT * FROM tasks")  # Query all tasks
    tasks = cursor.fetchall()  # Fetch all matching rows
    cursor.close()  # Close the cursor
    conn.close()  # Close the connection
    return tasks  # Return the task list


@app.get("/tasks/{task_id}")  # Register the route that fetches a single task
def get_task(task_id: int):  # Handler that returns one task by id
    conn = get_connection()  # Open a database connection
    cursor = conn.cursor(dictionary=True)  # Open a cursor that returns rows as dictionaries
    cursor.execute("SELECT * FROM tasks WHERE id = %s", (task_id,))  # Query the task with the given id
    task = cursor.fetchone()  # Fetch the single matching row, if any
    cursor.close()  # Close the cursor
    conn.close()  # Close the connection
    if not task:  # Check whether a task was found
        raise HTTPException(status_code=404, detail="Task not found")  # Signal that no task matched the id
    return task  # Return the matching task


@app.post("/tasks", status_code=201)  # Register the route that creates a task
def create_task(task: Task):  # Handler that accepts a new task payload
    conn = get_connection()  # Open a database connection
    cursor = conn.cursor(dictionary=True)  # Open a cursor that returns rows as dictionaries
    cursor.execute(  # Insert the new task row
        "INSERT INTO tasks (title, description, status, priority) VALUES (%s, %s, %s, %s)",  # Insert statement
        (task.title, task.description, task.status, task.priority),  # Values bound to the insert statement
    )
    conn.commit()  # Commit the transaction so the insert is saved
    new_id = cursor.lastrowid  # Read back the auto-generated id of the new row
    cursor.execute("SELECT * FROM tasks WHERE id = %s", (new_id,))  # Re-fetch the newly created task
    new_task = cursor.fetchone()  # Read the fetched row
    cursor.close()  # Close the cursor
    conn.close()  # Close the connection
    return new_task  # Return the newly created task


@app.put("/tasks/{task_id}")  # Register the route that updates a task
def update_task(task_id: int, task: Task):  # Handler that replaces an existing task
    conn = get_connection()  # Open a database connection
    cursor = conn.cursor(dictionary=True)  # Open a cursor that returns rows as dictionaries
    cursor.execute(  # Update the task row matching the given id
        "UPDATE tasks SET title=%s, description=%s, status=%s, priority=%s WHERE id=%s",  # Update statement
        (task.title, task.description, task.status, task.priority, task_id),  # Values bound to the update statement
    )
    conn.commit()  # Commit the transaction so the update is saved
    if cursor.rowcount == 0:  # Check whether any row was actually updated
        cursor.close()  # Close the cursor before returning
        conn.close()  # Close the connection before returning
        raise HTTPException(status_code=404, detail="Task not found")  # Signal that no task matched the id
    cursor.execute("SELECT * FROM tasks WHERE id = %s", (task_id,))  # Re-fetch the updated task
    updated = cursor.fetchone()  # Read the fetched row
    cursor.close()  # Close the cursor
    conn.close()  # Close the connection
    return updated  # Return the updated task


@app.delete("/tasks/{task_id}")  # Register the route that deletes a task
def delete_task(task_id: int):  # Handler that removes a task by id
    conn = get_connection()  # Open a database connection
    cursor = conn.cursor(dictionary=True)  # Open a cursor that returns rows as dictionaries
    cursor.execute("SELECT * FROM tasks WHERE id = %s", (task_id,))  # Look up the task before deleting it
    task = cursor.fetchone()  # Read the fetched row, if any
    if not task:  # Check whether the task exists
        cursor.close()  # Close the cursor before returning
        conn.close()  # Close the connection before returning
        raise HTTPException(status_code=404, detail="Task not found")  # Signal that no task matched the id
    cursor.execute("DELETE FROM tasks WHERE id = %s", (task_id,))  # Delete the task row
    conn.commit()  # Commit the transaction so the delete is saved
    cursor.close()  # Close the cursor
    conn.close()  # Close the connection
    return {"message": "Task deleted", "task": task}  # Confirm deletion and echo the removed task

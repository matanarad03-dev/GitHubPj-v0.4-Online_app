-- Create the database used by the task manager application
CREATE DATABASE IF NOT EXISTS task_manager;  -- Create the schema only if it does not already exist

-- Switch to the task manager database for the statements below
USE task_manager;  -- Select task_manager as the active database

-- Create the table that stores individual tasks
CREATE TABLE IF NOT EXISTS tasks (  -- Create the tasks table only if it does not already exist
    id INT AUTO_INCREMENT PRIMARY KEY,  -- Unique auto-incrementing identifier for each task
    title VARCHAR(200) NOT NULL,  -- Required short title of the task
    description TEXT,  -- Optional longer description of the task
    status VARCHAR(20) NOT NULL DEFAULT 'pending',  -- Task status: pending, in_progress, or done
    priority VARCHAR(10) NOT NULL DEFAULT 'medium'  -- Task priority: low, medium, or high
);  -- End of the tasks table definition

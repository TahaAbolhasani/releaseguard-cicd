import os
import sqlite3
from flask import Flask, jsonify, request, render_template

app = Flask(__name__)

VERSION = "1.0.7"
DATABASE = os.getenv("DB_PATH", "tasks.db")
ENVIRONMENT = os.getenv("APP_ENV", "development")


def init_db():
    with sqlite3.connect(DATABASE) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                priority TEXT DEFAULT 'medium'
            )
        """)


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/health")
def health():
    return jsonify(status="healthy")


@app.get("/version")
def version():
    return jsonify(version=VERSION, environment=ENVIRONMENT)


@app.get("/api/tasks")
def get_tasks():
    with sqlite3.connect(DATABASE) as conn:
        conn.row_factory = sqlite3.Row
        tasks = conn.execute("SELECT * FROM tasks").fetchall()
    return jsonify([dict(task) for task in tasks])


@app.post("/api/tasks")
def create_task():
    data = request.get_json(silent=True) or {}
    title = data.get("title", "")

    if not isinstance(title, str) or not title.strip():
        return jsonify(error="Title is required"), 400

    priority = data.get("priority", "medium")

    if priority not in ("low", "medium", "high"):
        return jsonify(error="Invalid priority"), 400

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.execute(
            "INSERT INTO tasks (title, priority) VALUES (?, ?)",
            (title.strip(), priority)
        )
        task_id = cursor.lastrowid

    return jsonify(id=task_id, message="Task created"), 201


@app.patch("/api/tasks/<int:task_id>")
def update_task(task_id):
    data = request.get_json(silent=True) or {}
    status = data.get("status")

    if status not in ("pending", "in_progress", "done"):
        return jsonify(error="Invalid status"), 400

    with sqlite3.connect(DATABASE) as conn:
        result = conn.execute(
            "UPDATE tasks SET status=? WHERE id=?",
            (status, task_id)
        )

    if result.rowcount == 0:
        return jsonify(error="Task not found"), 404

    return jsonify(message="Task updated")


@app.delete("/api/tasks/<int:task_id>")
def delete_task(task_id):
    with sqlite3.connect(DATABASE) as conn:
        result = conn.execute(
            "DELETE FROM tasks WHERE id=?", (task_id,)
        )

    if result.rowcount == 0:
        return jsonify(error="Task not found"), 404

    return jsonify(message="Task deleted")


app.template_folder = "app/templates"
app.static_folder = "app/static"

def create_app():
    init_db()
    return app


if __name__ == "__main__":
    create_app()
    app.run(host=os.getenv("APP_HOST", "127.0.0.1"), port=5000)
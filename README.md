# Flask Task Board

A task management web application built with Flask, Jinja2, SQLite, and responsive CSS.

## Features
- User registration, login, and logout with hashed passwords (`werkzeug.security`)
- User-scoped task storage in SQLite (`tasks.db`)
- Create, toggle completion status, and delete tasks
- Responsive layout for desktop and mobile screens

## Run Locally
```bash
pip install -r requirements.txt
python app.py
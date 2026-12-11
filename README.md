# Online Class Attendance System

A Flask-based online class system for student registration, login, attendance, assessments, quizzes, and admin management.

## Features

- Student registration and login
- Dashboard with course overview
- Attendance tracking
- Material uploads and downloads
- Quiz and result tracking
- Assessment submission records
- Admin dashboard and management pages

## Tech Stack

- Python
- Flask
- SQLite
- HTML, CSS, JavaScript

## Project Structure

- `app.py` - main Flask application
- `templates/` - HTML templates
- `static/` - CSS and JavaScript files
- `materials/` - uploaded learner materials
- `database.db` - SQLite database

## Run the Project

1. Open a terminal in the project folder.
2. Create and activate a virtual environment if needed.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Start the app:

```bash
python app.py
```

5. Open the browser at:

```text
http://127.0.0.1:5000
```

## Default Admin

- Username: `admin`
- Password: `Admin@12345`

## Notes

This project uses SQLite for local data storage and is intended for educational/demo use.

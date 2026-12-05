# CampusFind — Campus Lost & Found Portal

A beginner-friendly full-stack web application for a university campus. Students can publish lost/found item reports, search and filter reports, and contact the reporter. An administrator can log in and delete inappropriate or duplicate reports.

## Technology
- Frontend: HTML, CSS, JavaScript
- Backend: Python + Flask
- Database: SQLite
- Target OS: Kali Linux (also works on other systems with Python)

## Features
1. Browse all lost and found reports.
2. Search by item name, description, or location.
3. Filter reports by Lost/Found status and category.
4. Submit a lost or found item report.
5. View report details and contact the reporter by email.
6. Admin login and dashboard.
7. Admin can delete a report.
8. Responsive layout for desktop and mobile.

## Run on Kali Linux

Open a terminal in this project directory.

### 1. Check Python
```bash
python3 --version
```

### 2. Create a virtual environment
```bash
python3 -m venv venv
```

If Kali says the venv module is missing:
```bash
sudo apt update
sudo apt install python3-venv
```
Then run the virtual environment command again.

### 3. Activate it
```bash
source venv/bin/activate
```

### 4. Install dependencies
```bash
pip install -r requirements.txt
```

### 5. Start the application
```bash
python app.py
```

### 6. Open in your browser
Visit:
http://127.0.0.1:5000

Stop the server with `Ctrl + C`. To leave the virtual environment, run `deactivate`.

## Demo admin account
- Username: `admin`
- Password: `admin123`

Open the Admin link in the website to sign in. This is a demo account for coursework. Change the password and Flask secret key before any real deployment.

## Project folder structure
```text
campus_lost_found_portal/
├── app.py
├── requirements.txt
├── README.md
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── report.html
│   ├── detail.html
│   ├── admin_login.html
│   ├── admin.html
│   └── 404.html
└── static/
    ├── css/
    │   └── style.css
    └── js/
        └── main.js
```

The SQLite database file (`lost_found.db`) is created automatically the first time the app runs.

## Notes
- This is a coursework/demo project, not a production-ready service.
- The demo app runs locally on Kali Linux at `127.0.0.1:5000`.
- Email contact uses the visitor's default email application via a `mailto:` link; the app does not send email itself.
- Do not post private or sensitive information in reports.

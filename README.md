# MyCare Hospital Management Demo

A demo Flask app for hospital operations: user roles, patient files, appointments, clinical notes, and audit logs.

## Features
- Role-based access: tech director, president, doctor, clerk, and patient
- Patient self-registration and secure login by ID or email
- Admin clerks create patient files and manage appointment approvals
- Doctors view patient history and add notes
- Patients book appointments and review their requests
- President dashboard with analytics and audit logs
- Secure deletion using an authorization code for sensitive file removal

## Setup
1. Create a Python virtual environment
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. Install dependencies
   ```powershell
   pip install -r requirements.txt
   ```
3. Run the app
   ```powershell
   python app.py
   ```
4. Open `http://127.0.0.1:5000`

## Initial Login
- Tech Director account is auto-created on first run:
  - Email: `tech@hospital.demo`
  - ID Number: `TECH-001`
  - Password: `TechDirector@2026`

## Notes
- Update `SECRET_KEY` and `ADMIN_DELETE_CODE` in `config.py` for production.
- The SQLite database file is `mycare.db`.

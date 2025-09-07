# RecruitPro – Applicant Tracking System (Flask)

![Dashboard](docs/screenshot-dashboard.png)
![Pipeline](docs/screenshot-pipeline.png)
![Application](docs/screenshot-application.png)


A professional‑looking **ATS** for small teams. Create jobs, add candidates, move them through stages, take notes, and upload CVs. Built with **Flask, SQLAlchemy, Flask‑Login, WTForms, Bootstrap 5, HTMX**.

## Features
- User authentication (register/login/logout)
- Post jobs and view a **Kanban-style pipeline** (Applied → Screening → Interview → Offer)
- Add candidates with CV (PDF) upload
- Move candidates between stages with instant updates (HTMX)
- Candidate detail page with notes and activity log
- Demo `/seed` endpoint to create a sample user, job, and candidate

## Setup
```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
python app.py
```
Then visit **http://127.0.0.1:5000/seed** (it will redirect to login) to generate demo data. Login or create an account.

## Structure
```
recruitpro_ats/
├─ app.py
├─ requirements.txt
└─ templates/
   ├─ layout.html
   ├─ dashboard.html
   ├─ login.html
   ├─ register.html
   ├─ job_form.html
   ├─ job_view.html
   ├─ candidate_new.html
   ├─ application_view.html
   └─ _application_card.html
```

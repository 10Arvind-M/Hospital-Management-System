**Hospital Management System**
A full‑stack hospital management application built with:

Flask + SQLAlchemy + JWT Auth (Backend)

Vue.js (Frontend)

Celery + Redis for scheduled jobs, reminders, reports

Role-based dashboards for Admin, Doctor, Patient

Caching with Redis

Asynchronous tasks with Celery

Features
Admin
Add / Update / Delete doctors

Add / Update departments

View all patients

View all appointments

View doctor history

View patient history

Dashboard stats

View upcoming & past appointments

Doctor
Update profile

Provide availability for next 7 days

View today’s appointments

View all appointments

Mark appointment as Completed or Cancelled

Add/update prescriptions

View patient history

Patient
View departments

View doctors

View doctor availability

Book appointment

Cancel appointment

View treatment

View own appointment history

Download appointment CSV

Request email of full treatment history (Celery > Email)

System-level
Redis caching for fast repeated reads

Celery scheduled tasks:

Daily appointment reminders

Monthly doctor reports

Celery user-triggered tasks:

Patient medical history CSV email

1.Create Virtual Environment & Install Requirements

2.Set Environment Variables (.env) like redis_url,mail_port,mail_username etc.

3.Start redis server

4.run python seed_data.py to initialise sample data

5.run flask:python app.py

6.run celery

6.1Start Celery Worker
celery -A tasks.celery worker --loglevel=info -P solo

6.2Start Celery Beat
celery -A tasks.celery beat --loglevel=info

7.run frontend :npm run serve

8.Test cache,celery tasks and API endpoints.

import os
from celery import Celery
from celery.schedules import crontab
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
import csv, io
import traceback
from dotenv import load_dotenv

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")


celery = Celery("hospital_tasks", broker=REDIS_URL, backend=REDIS_URL)
celery.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone=os.getenv("CELERY_TIMEZONE", "UTC"),
    enable_utc=True,
)


celery.conf.broker_connection_retry_on_startup = True

celery.conf.beat_schedule = {
    "daily-reminders": {
        "task": "tasks.send_appointment_reminders",
        "schedule": crontab(hour=8, minute=0),
    },
    "monthly-reports": {
        "task": "tasks.generate_monthly_report",
        "schedule": crontab(0, 0, day_of_month="1"),
    },
}
celery.conf.beat_schedule["run-immediately-test"] = {
    "task": "tasks.send_appointment_reminders",
    "schedule": 10.0,  
    "options": {"expires": 2},
}

import redis
redis_client = redis.Redis.from_url(REDIS_URL)

def make_flask_app():
    from flask import Flask
    import sys
    import os

    base_dir = os.path.dirname(os.path.abspath(__file__))
    if base_dir not in sys.path:
        sys.path.insert(0, base_dir)

    from extensions import db

    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "SQLALCHEMY_DATABASE_URI", "sqlite:///hospital.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = (
        os.getenv("SQLALCHEMY_TRACK_MODIFICATIONS", "False") == "True"
    )

    db.init_app(app)
    return app

SMTP_SERVER = os.getenv("MAIL_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("MAIL_PORT", "587"))
SMTP_USERNAME = os.getenv("MAIL_USERNAME")
SMTP_PASSWORD = os.getenv("MAIL_PASSWORD")

def send_email(to_email, subject, body):
    if not SMTP_USERNAME or not SMTP_PASSWORD:
        print("send_email: SMTP credentials missing, not sending")
        return False

    msg = MIMEMultipart()
    msg["From"] = SMTP_USERNAME
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "html"))

    try:
        print("send_email: connecting to SMTP server", SMTP_SERVER, SMTP_PORT)
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.send_message(msg)
        print("send_email: successfully sent to", to_email)
        return True
    except Exception as exc:
        print("send_email error:", exc)
        return False

@celery.task(name="tasks.send_appointment_reminders")
def send_appointment_reminders():

    app = make_flask_app()
    with app.app_context():
        from models.models import Appointment, Treatment, Doctor, Patient

        today = datetime.now().date()
        print("=== CELERY: today =", today)

        appointments = Appointment.query.filter(
            Appointment.date == today, Appointment.status == "booked"
        ).all()

        print("=== CELERY: appointments fetched =", len(appointments))
        for a in appointments:
            print("   ->", a.id, a.date, a.status)

        sent_count = 0

        for a in appointments:
            patient = a.patient
            doctor = a.doctor
            if not patient:
                continue
            recipient_email = patient.email or f"{patient.name}@example.com"
            email_body = f"""
                <h2>Appointment Reminder</h2>
                <p>Dear {patient.name},</p>
                <p>This is a reminder for your appointment with Dr. {doctor.name if doctor else 'N/A'} at {a.time} on {a.date}.</p>
            """
            ok = send_email(recipient_email, "Appointment Reminder", email_body)
            if ok:
                sent_count += 1

        return {
            "date": str(today),
            "total_appointments": len(appointments),
            "emails_sent": sent_count,
        }

@celery.task(name="tasks.generate_monthly_report", bind=True)
def generate_monthly_report(self):
    """
    Generate a monthly summary per doctor and email them a small report.
    """
    try:
        app = make_flask_app()
    except Exception as exc:
        print("generate_monthly_report: create_app failed:", exc)
        traceback.print_exc()
        return {"status": "error", "error": "create_app_failed", "detail": str(exc)}

    with app.app_context():
        from models.models import Appointment, Doctor
        today = datetime.now().date()
        last_month_end = today.replace(day=1) - timedelta(days=1)
        last_month_start = last_month_end.replace(day=1)
        doctors = Doctor.query.all()
        results = []
        for d in doctors:
            appts = Appointment.query.filter(
                Appointment.doctor_id == d.id,
                Appointment.date.between(last_month_start, last_month_end)
            ).order_by(Appointment.date).all()

            html = f"<h2>Report for Dr. {d.name} — {last_month_start.strftime('%B %Y')}</h2>"
            html += f"<p>Total appointments: {len(appts)}</p><ul>"
            csv_buf = io.StringIO()
            csv_writer = csv.writer(csv_buf)
            csv_writer.writerow(["Date","Patient","Status"])
            for a in appts:
                p_name = a.patient.name if a.patient else "N/A"
                html += f"<li>{a.date} — {p_name} — {a.status}</li>"
                csv_writer.writerow([str(a.date), p_name, a.status])
            html += "</ul>"

            # email (attach CSV)
            recipient = d.email or f"{d.name.replace(' ','').lower()}@example.com"
            try:
                msg = MIMEMultipart()
                msg["From"] = SMTP_USERNAME or "no-reply@example.com"
                msg["To"] = recipient
                msg["Subject"] = f"Monthly Report - {last_month_start.strftime('%B %Y')}"
                msg.attach(MIMEText(html, "html"))
                csv_content = csv_buf.getvalue()
                part = MIMEApplication(csv_content.encode("utf-8"), Name=f"Dr_{d.name.replace(' ','_')}_report_{last_month_start.strftime('%b_%Y')}.csv")
                part['Content-Disposition'] = f'attachment; filename="report_{d.id}_{last_month_start.strftime("%b_%Y")}.csv"'
                msg.attach(part)

                if SMTP_USERNAME and SMTP_PASSWORD:
                    import smtplib
                    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
                        server.starttls()
                        server.login(SMTP_USERNAME, SMTP_PASSWORD)
                        server.send_message(msg)
                    print(f"generate_monthly_report: emailed {recipient}")
                    results.append({"doctor_id": d.id, "emailed": True, "recipient": recipient, "count": len(appts)})
                else:
                    print("generate_monthly_report: SMTP missing - would send to", recipient)
                    results.append({"doctor_id": d.id, "emailed": False, "recipient": recipient, "count": len(appts)})
            except Exception as exc:
                print("generate_monthly_report: email error for doctor", d.id, exc)
                traceback.print_exc()
                results.append({"doctor_id": d.id, "emailed": False, "error": str(exc), "count": len(appts)})

        return {"status": "ok", "month": last_month_start.strftime("%Y-%m"), "results": results}


from datetime import datetime
import io
import csv
import traceback
from email.mime.application import MIMEApplication
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

@celery.task(name="tasks.generate_patient_history_csv", bind=True)
def generate_patient_history_csv(self, patient_name: str):
    print("generate_patient_history_csv: received request:", getattr(self, "request", None))
    if not patient_name or not isinstance(patient_name, str):
        return {"status": "error", "error": "invalid_patient_name", "detail": "patient_name must be a non-empty string"}

   
    try:
        app = make_flask_app()
    except Exception as exc:
        print("generate_patient_history_csv: make_flask_app failed:", exc)
        traceback.print_exc()
        return {"status": "error", "error": "make_flask_app_failed", "detail": str(exc)}

    with app.app_context():
        try:
            from models.models import Patient, Appointment, Treatment, Doctor
        except Exception as exc:
            print("generate_patient_history_csv: model import failed:", exc)
            traceback.print_exc()
            return {"status": "error", "error": "import_models_failed", "detail": str(exc)}

        pname = patient_name.strip()
        try:
            matches = Patient.query.filter(Patient.name.ilike(pname)).all()
        except Exception as exc:
            print("generate_patient_history_csv: patient lookup DB error:", exc)
            traceback.print_exc()
            return {"status": "error", "error": "patient_lookup_failed", "detail": str(exc), "patient_name": pname}


        if not matches:
            matches = Patient.query.filter(Patient.name.ilike(f"%{pname}%")).all()

        if not matches:
            sample = [p.name for p in Patient.query.limit(10).all()]
            print(f"generate_patient_history_csv: no patient match for '{pname}'. suggestions:", sample)
            return {"status": "error", "error": "patient_not_found", "patient_name": pname, "suggestions": sample}

        if len(matches) > 1:
            print(f"generate_patient_history_csv: WARNING multiple matches for '{pname}' (count={len(matches)}). Using first match.")

        patient = matches[0]
        patient_id = patient.id
        patient_email = (patient.email or "").strip()
        try:
            treatments = (
                Treatment.query
                .join(Appointment)
                .filter(Appointment.patient_id == patient_id)
                .order_by(Appointment.date.desc())
                .all()
            )
        except Exception as exc:
            print("generate_patient_history_csv: treatments query failed:", exc)
            traceback.print_exc()
            return {"status": "error", "error": "treatments_query_failed", "detail": str(exc), "patient_id": patient_id}

        print("generate_patient_history_csv: treatments count =", len(treatments))

        # Build CSV content
        try:
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(["AppointmentDate", "Doctor", "Diagnosis", "Prescription", "Notes"])
            doctor_emails_set = set()
            for t in treatments:
                appt = getattr(t, "appointment", None)
                date_str = ""
                if appt and getattr(appt, "date", None):
                    try:
                        date_str = appt.date.isoformat()
                    except Exception:
                        date_str = str(appt.date)
                doctor_name = ""
                if appt and getattr(appt, "doctor", None):
                    doctor_name = appt.doctor.name or ""
                    if getattr(appt.doctor, "email", None):
                        doctor_emails_set.add(appt.doctor.email.strip())
                writer.writerow([
                    date_str,
                    doctor_name,
                    getattr(t, "diagnosis", "") or "",
                    getattr(t, "prescription", "") or "",
                    getattr(t, "notes", "") or ""
                ])
            csv_content = buf.getvalue()
        except Exception as exc:
            print("generate_patient_history_csv: csv build failed:", exc)
            traceback.print_exc()
            return {"status": "error", "error": "csv_build_failed", "detail": str(exc), "patient_id": patient_id}

        redis_key = None
        try:
            if 'redis_client' in globals() and redis_client:
                redis_key = f"patient_history_csv_{patient_id}"
                redis_client.setex(redis_key, 3600, csv_content)
                print("generate_patient_history_csv: stored CSV in redis key:", redis_key)
            else:
                print("generate_patient_history_csv: redis_client missing; skipping redis storage")
        except Exception as exc:
            print("generate_patient_history_csv: redis setex error:", exc)
            traceback.print_exc()
            redis_key = None

        recipients = []
        if patient_email:
            recipients.append(patient_email)
        doctor_emails = sorted([e for e in doctor_emails_set if e])
        recipients.extend(doctor_emails)

        if not recipients:
            print("generate_patient_history_csv: no recipient emails found (patient and doctor emails missing).")
            return {
                "status": "ok",
                "patient_id": patient_id,
                "patient_name": patient.name,
                "records": len(treatments),
                "redis_key": redis_key,
                "email_ok": False,
                "note": "no recipient emails found"
            }

        subject = f"Medical History Report - {patient.name}"
        html_body = f"""
            <h2>Medical History for {patient.name}</h2>
            <p>Records: {len(treatments)}</p>
            <pre>{csv_content}</pre>
            <p>Regards,<br/>Hospital Management System</p>
        """

        # craft attachment
        attachment_name = f"{patient.name.replace(' ','_')}_history.csv"
        part = MIMEApplication(csv_content.encode("utf-8"), Name=attachment_name)
        part['Content-Disposition'] = f'attachment; filename="{attachment_name}"'
        sent_to = []
        email_ok_any = False
        try:
            if not SMTP_USERNAME or not SMTP_PASSWORD:
                print("generate_patient_history_csv: SMTP credentials missing - will not actually send emails. Recipients:", recipients)
                return {
                    "status": "ok",
                    "patient_id": patient_id,
                    "patient_name": patient.name,
                    "records": len(treatments),
                    "redis_key": redis_key,
                    "recipients": recipients,
                    "email_ok": False,
                    "note": "SMTP credentials missing - emails not sent; CSV stored in redis (if available)"
                }

            import smtplib
            with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
                server.starttls()
                server.login(SMTP_USERNAME, SMTP_PASSWORD)
                msg = MIMEMultipart()
                msg["From"] = SMTP_USERNAME
                msg["To"] = ", ".join(recipients)
                msg["Subject"] = subject
                msg.attach(MIMEText(html_body, "html"))
                msg.attach(part)

                server.send_message(msg)
                email_ok_any = True
                sent_to = recipients
                print("generate_patient_history_csv: email sent to:", recipients)
        except Exception as exc:
            print("generate_patient_history_csv: failed to send email:", exc)
            traceback.print_exc()
            email_ok_any = False

        return {
            "status": "ok" if email_ok_any or redis_key else "partial",
            "patient_id": patient_id,
            "patient_name": patient.name,
            "records": len(treatments),
            "redis_key": redis_key,
            "recipients": recipients,
            "email_ok": bool(email_ok_any),
        }

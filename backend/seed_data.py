# seed_data.py
from app import create_app
from extensions import db, hash_password
from models.models import User, Department, Doctor, Patient
from sqlalchemy.exc import IntegrityError

app = create_app()

def seed():
    with app.app_context():
        # Ensure tables created
        db.create_all()

        # create admin user if not exists
        if not User.query.filter_by(username='admin').first():
            u = User(username='admin', password=hash_password('admin123'), role='admin')
            db.session.add(u)
            print("Admin created: admin/admin123")

        # departments
        deps = [
            ('General Medicine', 'General health and consultations'),
            ('Cardiology', 'Heart related'),
            ('Orthopedics', 'Musculoskeletal')
        ]
        for name, desc in deps:
            if not Department.query.filter_by(name=name).first():
                d = Department(name=name, description=desc)
                db.session.add(d)

        db.session.flush()

        # create doctors
        if not User.query.filter_by(username='doc1').first():
            u1 = User(username='doc1', password=hash_password('doc123'), role='doctor')
            db.session.add(u1)
            db.session.flush()
            gm = Department.query.filter_by(name='General Medicine').first()
            doc = Doctor(
                user_id=u1.id,
                name='Dr. John Smith',
                specialization_id=gm.id if gm else None,
                experience=5,
                email='john@example.com',
                phone='9990001112'
            )
            db.session.add(doc)
            print("Doctor created: doc1/doc123")

        if not User.query.filter_by(username='doc2').first():
            u2 = User(username='doc2', password=hash_password('doc123'), role='doctor')
            db.session.add(u2)
            db.session.flush()
            card = Department.query.filter_by(name='Cardiology').first()
            doc = Doctor(
                user_id=u2.id,
                name='Dr. Sarah Jones',
                specialization_id=card.id if card else None,
                experience=8,
                email='sarah@example.com',
                phone='9990002223'
            )
            db.session.add(doc)
            print("Doctor created: doc2/doc123")

        # sample patient
        if not User.query.filter_by(username='patient1').first():
            up = User(username='patient1', password=hash_password('patient123'), role='patient')
            db.session.add(up)
            db.session.flush()
            p = Patient(
                user_id=up.id,
                name='Sample Patient',
                email='arvindmurali688@gmail.com',
                phone='9990003334'
            )
            db.session.add(p)
            print("Patient created: patient1/patient123")

        try:
            db.session.commit()
            print("Seeding completed.")
        except IntegrityError as e:
            db.session.rollback()
            print("Seeding had integrity error:", e)


if __name__ == '__main__':
    seed()

# routes/doctor_routes.py
from flask import Blueprint, request, jsonify, current_app
from extensions import db
from models.models import Doctor, DoctorAvailability, Appointment, Treatment
import jwt
from functools import wraps
from datetime import datetime, date

# caching helpers
from cache import clear_cache_for_pattern, invalidate_entity_cache

bp = Blueprint('doctor', __name__)

def doctor_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        hdr = request.headers.get('Authorization', '')
        if not hdr.startswith('Bearer '):
            return jsonify({'error': 'Authorization required'}), 401
        token = hdr.split(' ', 1)[1]
        try:
            payload = jwt.decode(token, current_app.config['JWT_SECRET_KEY'], algorithms=['HS256'])
        except Exception as e:
            return jsonify({'error': 'invalid token', 'detail': str(e)}), 401
        if payload.get('role') != 'doctor':
            return jsonify({'error': 'forbidden - doctor only'}), 403
        sub = payload.get('sub')
        try:
            user_id = int(sub)
        except (TypeError, ValueError):
            return jsonify({'error': 'invalid token payload'}), 401
        doc = Doctor.query.filter_by(user_id=user_id).first()
        if not doc:
            return jsonify({'error': 'doctor profile not found'}), 404
        request.doctor = doc
        return fn(*args, **kwargs)
    return wrapper

# Profile
@bp.route('/profile', methods=['GET','PUT'])
@doctor_required
def doctor_profile():
    if request.method == 'GET':
        return jsonify(request.doctor.to_dict()), 200
    data = request.get_json() or {}
    doc = request.doctor
    doc.name = data.get('name', doc.name)
    doc.email = data.get('email', doc.email)
    doc.phone = data.get('phone', doc.phone)
    doc.experience = data.get('experience', doc.experience)
    if 'specialization_id' in data:
        doc.specialization_id = data.get('specialization_id')
    db.session.commit()

    # invalidate cached doctor entity & lists
    try:
        invalidate_entity_cache('doctor', doc.id)
        clear_cache_for_pattern('doctors_dept:*')
    except Exception:
        pass

    return jsonify({'message': 'profile updated', 'doctor': doc.to_dict()}), 200

# Availability
@bp.route('/availability', methods=['POST'])
@doctor_required
def set_availability():
    data = request.get_json() or {}
    date_str = data.get('date')
    if not date_str:
        return jsonify({'error': 'date required (YYYY-MM-DD)'}), 400
    try:
        date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
    except Exception:
        return jsonify({'error': 'invalid date format'}), 400

    def parse_t(s):
        if not s: return None
        try:
            return datetime.strptime(s, '%H:%M').time()
        except Exception:
            return None

    av = DoctorAvailability.query.filter_by(doctor_id=request.doctor.id, date=date_obj).first()
    if not av:
        av = DoctorAvailability(doctor_id=request.doctor.id, date=date_obj)
        db.session.add(av)
    av.morning_start = parse_t(data.get('morning_start'))
    av.morning_end = parse_t(data.get('morning_end'))
    av.evening_start = parse_t(data.get('evening_start'))
    av.evening_end = parse_t(data.get('evening_end'))
    db.session.commit()

    # invalidate availability caches for this doctor
    try:
        # If you use keys like 'doctor_avail:{doctor_id}:{date}' in caching, remove them
        clear_cache_for_pattern(f'doctor_avail:{request.doctor.id}:*')
    except Exception:
        pass

    return jsonify({'message': 'availability set', 'availability': av.to_dict()}), 200

@bp.route('/availability', methods=['GET'])
@doctor_required
def get_own_availability():
    today = date.today()
    avs = DoctorAvailability.query.filter(DoctorAvailability.doctor_id==request.doctor.id, DoctorAvailability.date >= today).order_by(DoctorAvailability.date).all()
    return jsonify([a.to_dict() for a in avs]), 200

# Appointments
@bp.route('/appointments', methods=['GET'])
@doctor_required
def upcoming_appointments():
    today = date.today()
    appts = Appointment.query.filter(Appointment.doctor_id==request.doctor.id, Appointment.date >= today).order_by(Appointment.date, Appointment.time).all()
    return jsonify([a.to_dict() for a in appts]), 200

@bp.route('/appointments/today', methods=['GET'])
@doctor_required
def todays_appointments():
    today = date.today()
    appts = Appointment.query.filter_by(doctor_id=request.doctor.id, date=today).order_by(Appointment.time).all()
    return jsonify([a.to_dict() for a in appts]), 200

@bp.route('/appointments/<int:appointment_id>/complete', methods=['POST'])
@doctor_required
def mark_complete(appointment_id):
    appt = Appointment.query.get_or_404(appointment_id)
    if appt.doctor_id != request.doctor.id:
        return jsonify({'error': 'not your appointment'}), 403
    data = request.get_json() or {}
    appt.status = 'completed'

    # payment handling - if unpaid and doctor requests to mark as paid or default cash
    if not appt.paid:
        if data.get('paid'):
            appt.paid = True
            appt.payment_method = data.get('payment_method') or appt.payment_method or 'cash'
        else:
            # if doctor marks complete without paid flag, treat as cash by default
            appt.paid = True
            appt.payment_method = appt.payment_method or 'cash'

    # treatment handling if included in payload
    txdata = data.get('treatment')
    if txdata:
        if appt.treatment:
            t = appt.treatment
            t.diagnosis = txdata.get('diagnosis', t.diagnosis)
            t.prescription = txdata.get('prescription', t.prescription)
            t.notes = txdata.get('notes', t.notes)
        else:
            t = Treatment(appointment_id=appt.id, diagnosis=txdata.get('diagnosis'), prescription=txdata.get('prescription'), notes=txdata.get('notes'))
            db.session.add(t)

    db.session.commit()

    # Invalidate caches that may depend on appointment or patient/doctor summaries
    try:
        clear_cache_for_pattern(f'appointments_patient:{appt.patient_id}:*')
        clear_cache_for_pattern(f'appointments_doctor:{appt.doctor_id}:*')
    except Exception:
        pass

    return jsonify({'message': 'appointment marked completed', 'appointment': appt.to_dict()}), 200

# History & patient-specific
@bp.route('/history', methods=['GET'])
@doctor_required
def doctor_history():
    appts = Appointment.query.filter_by(doctor_id=request.doctor.id).order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    return jsonify([a.to_dict() for a in appts]), 200

@bp.route('/patients/<int:patient_id>/history', methods=['GET'])
@doctor_required
def patient_history(patient_id):
    appts = Appointment.query.filter_by(doctor_id=request.doctor.id, patient_id=patient_id).order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    return jsonify([a.to_dict() for a in appts]), 200


@bp.route('/appointments/<int:appointment_id>/prescription', methods=['POST'])
@doctor_required
def add_prescription(appointment_id):
    appt = Appointment.query.get_or_404(appointment_id)
    if appt.doctor_id != request.doctor.id:
        return jsonify({'error': 'not your appointment'}), 403

    data = request.get_json() or {}
    if not any(k in data for k in ('diagnosis', 'prescription', 'notes')):
        return jsonify({'error': 'nothing to update'}), 400

    if appt.treatment:
        t = appt.treatment
        t.diagnosis = data.get('diagnosis', t.diagnosis)
        t.prescription = data.get('prescription', t.prescription)
        t.notes = data.get('notes', t.notes)
    else:
        t = Treatment(appointment_id=appt.id,
                      diagnosis=data.get('diagnosis'),
                      prescription=data.get('prescription'),
                      notes=data.get('notes'))
        db.session.add(t)

    db.session.commit()

    # Invalidate caches if needed (appointment / patient history)
    try:
        clear_cache_for_pattern(f'appointments_patient:{appt.patient_id}:*')
    except Exception:
        pass

    return jsonify({'message': 'prescription saved', 'treatment': t.to_dict() if hasattr(t, 'to_dict') else {
        'appointment_id': t.appointment_id,
        'diagnosis': t.diagnosis,
        'prescription': t.prescription,
        'notes': t.notes
    }}), 200

@bp.route('/appointments/<int:appointment_id>/treatment', methods=['GET'])
@doctor_required
def get_appointment_treatment(appointment_id):
    appt = Appointment.query.get_or_404(appointment_id)
    if appt.doctor_id != request.doctor.id:
        return jsonify({'error': 'not your appointment'}), 403
    if not appt.treatment:
        return jsonify({'treatment': None}), 200
    t = appt.treatment
    return jsonify({'treatment': t.to_dict() if hasattr(t, 'to_dict') else {
        'appointment_id': t.appointment_id,
        'diagnosis': t.diagnosis,
        'prescription': t.prescription,
        'notes': t.notes
    }}), 200

# routes/admin_routes.py
from flask import Blueprint, request, jsonify, current_app
from extensions import db
from models.models import User, Doctor, Patient, Department, Appointment, Treatment
import jwt
from functools import wraps
from cache import clear_cache_for_pattern, invalidate_entity_cache

bp = Blueprint('admin', __name__)

def admin_required(fn):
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
        if payload.get('role') != 'admin':
            return jsonify({'error': 'forbidden - admin only'}), 403
        request.admin_id = payload.get('sub')
        return fn(*args, **kwargs)
    return wrapper
# Departments
@bp.route('/departments', methods=['GET'])
@admin_required
def list_departments():
    deps = Department.query.all()
    return jsonify([{'id': d.id, 'name': d.name, 'description': d.description} for d in deps]), 200

@bp.route('/departments', methods=['POST'])
@admin_required
def add_department():
    data = request.get_json() or {}
    name = data.get('name')
    desc = data.get('description')
    if not name:
        return jsonify({'error': 'name required'}), 400
    existing = Department.query.filter_by(name=name).first()
    if existing:
        return jsonify({'error': 'department exists', 'id': existing.id}), 409
    d = Department(name=name, description=desc)
    db.session.add(d)
    db.session.commit()

    try:
        clear_cache_for_pattern('doctors_dept:*')  # doctor lists by dept
    except Exception:
        pass

    return jsonify({'message': 'department added', 'department': {'id': d.id, 'name': d.name, 'description': d.description}}), 201

@bp.route('/doctors', methods=['GET'])
@admin_required
def list_doctors():
    docs = Doctor.query.all()
    return jsonify([d.to_dict() for d in docs]), 200

@bp.route('/doctors', methods=['POST'])
@admin_required
def add_doctor():
    from extensions import hash_password

    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')
    name = data.get('name')
    specialization_id = data.get('specialization_id')
    department_name = data.get('department_name') or data.get('department')
    experience = data.get('experience', 0)
    email = data.get('email')
    phone = data.get('phone')

    if not username or not password or not name:
        return jsonify({'error': 'username,password,name required'}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({'error': 'username exists'}), 409

    dept_id = specialization_id
    if not dept_id and department_name:
        dept = Department.query.filter_by(name=department_name).first()
        if not dept:
            dept = Department(name=department_name, description='')
            db.session.add(dept)
            db.session.flush()
        dept_id = dept.id

    u = User(username=username, password=hash_password(password), role='doctor')
    db.session.add(u)
    db.session.flush()
    d = Doctor(
        user_id=u.id,
        name=name,
        specialization_id=dept_id,
        experience=experience or 0,
        email=email,
        phone=phone,
        is_active=True
    )
    db.session.add(d)
    db.session.commit()

    try:
        clear_cache_for_pattern('doctors_dept:*')
        invalidate_entity_cache('doctor', d.id)
    except Exception:
        pass

    return jsonify({'message': 'doctor added', 'doctor': d.to_dict()}), 201

@bp.route('/doctors/<int:doctor_id>', methods=['PUT'])
@admin_required
def update_doctor(doctor_id):
    doc = Doctor.query.get_or_404(doctor_id)
    data = request.get_json() or {}
    doc.name = data.get('name', doc.name)
    doc.experience = data.get('experience', doc.experience)
    doc.email = data.get('email', doc.email)
    doc.phone = data.get('phone', doc.phone)
    if 'specialization_id' in data:
        doc.specialization_id = data.get('specialization_id')
    department_name = data.get('department_name') or data.get('department')
    if department_name:
        dept = Department.query.filter_by(name=department_name).first()
        if not dept:
            dept = Department(name=department_name, description='')
            db.session.add(dept)
            db.session.flush()
        doc.specialization_id = dept.id
    if 'is_active' in data:
        doc.is_active = bool(data.get('is_active'))
    db.session.commit()

    try:
        clear_cache_for_pattern('doctors_dept:*')
        invalidate_entity_cache('doctor', doc.id)
    except Exception:
        pass

    return jsonify({'message': 'doctor updated', 'doctor': doc.to_dict()}), 200

@bp.route('/doctors/<int:doctor_id>', methods=['DELETE'])
@admin_required
def delete_doctor(doctor_id):
    doc = Doctor.query.get_or_404(doctor_id)
    doc.is_active = False
    db.session.commit()

    try:
        clear_cache_for_pattern('doctors_dept:*')
        invalidate_entity_cache('doctor', doc.id)
    except Exception:
        pass

    return jsonify({'message': 'doctor marked inactive'}), 200

@bp.route('/patients', methods=['GET'])
@admin_required
def list_patients():
    pats = Patient.query.all()
    return jsonify([p.to_dict() for p in pats]), 200

@bp.route('/patients/<int:patient_id>/history', methods=['GET'])
@admin_required
def patient_history(patient_id):
    appts = Appointment.query.filter_by(patient_id=patient_id).order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    return jsonify([a.to_dict() for a in appts]), 200

@bp.route('/doctors/<int:doctor_id>/history', methods=['GET'])
@admin_required
def doctor_history(doctor_id):
    doc = Doctor.query.get_or_404(doctor_id)
    appts = Appointment.query.filter_by(doctor_id=doctor_id).order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    return jsonify([a.to_dict() for a in appts]), 200

@bp.route('/stats', methods=['GET'])
@admin_required
def stats():
    total_doctors = Doctor.query.filter_by(is_active=True).count()
    total_patients = Patient.query.count()
    total_appointments = Appointment.query.count()
    upcoming = Appointment.query.filter(Appointment.status == 'booked').count()
    completed = Appointment.query.filter(Appointment.status == 'completed').count()
    return jsonify({
        'doctorsCount': total_doctors,
        'patientsCount': total_patients,
        'appointmentsCount': total_appointments,
        'upcoming': upcoming,
        'completed': completed
    }), 200

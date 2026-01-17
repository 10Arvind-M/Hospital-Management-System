from flask import Blueprint, request, jsonify, current_app
from extensions import db, hash_password, verify_password
from models.models import User, Doctor, Patient
import jwt
import datetime

bp = Blueprint('auth', __name__)


@bp.route('/register/patient', methods=['POST'])
def register_patient():
    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')
    name = data.get('name')
    email = data.get('email')
    phone = data.get('phone')

    if not username or not password or not name:
        return jsonify({'error': 'username, password, name required'}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({'error': 'username exists'}), 409

    user = User(username=username, password=hash_password(password), role='patient')
    db.session.add(user)
    db.session.flush()

    patient = Patient(user_id=user.id, name=name, email=email, phone=phone)
    db.session.add(patient)
    db.session.commit()
    return jsonify({'message': 'patient registered', 'user': user.to_dict()}), 201


@bp.route('/register/doctor', methods=['POST'])
def register_doctor():
    from models.models import Department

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
        return jsonify({'error': 'username, password, name required'}), 400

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

    user = User(username=username, password=hash_password(password), role='doctor')
    db.session.add(user)
    db.session.flush()

    doctor = Doctor(
        user_id=user.id,
        name=name,
        specialization_id=dept_id,
        experience=experience or 0,
        email=email,
        phone=phone,
        is_active=True,   # standard field used by routes/components
    )
    db.session.add(doctor)
    db.session.commit()
    return jsonify({'message': 'doctor registered', 'user': user.to_dict(), 'doctor': doctor.to_dict()}), 201


@bp.route('/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')
    expected_role = data.get('expected_role') 

    if not username or not password:
        return jsonify({'error': 'username and password required'}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not verify_password(user.password, password):
        return jsonify({'error': 'invalid credentials'}), 401

    # block inactive doctors
    if user.role == 'doctor':
        doc = Doctor.query.filter_by(user_id=user.id).first()
        if not doc or not getattr(doc, 'is_active', True):
            return jsonify({'error': 'doctor_inactive', 'message': 'Doctor is inactive/blacklisted'}), 403

    if expected_role and user.role != expected_role:
        return jsonify({
            'error': 'role_mismatch',
            'message': f"Stored role='{user.role}', expected='{expected_role}'"
        }), 403

    secret = current_app.config.get('JWT_SECRET_KEY') or current_app.config.get('SECRET_KEY')
    now = datetime.datetime.utcnow()
    payload = {
        'sub': str(user.id),
        'role': user.role,
        'iat': now.timestamp(),
        'exp': (now + datetime.timedelta(hours=8)).timestamp()
    }
    token = jwt.encode(payload, secret, algorithm='HS256')
    if isinstance(token, bytes):
        token = token.decode('utf-8')

    return jsonify({'token': token, 'user': user.to_dict()}), 200

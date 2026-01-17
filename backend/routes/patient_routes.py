# routes/patient_routes.py
from flask import Blueprint, request, jsonify, current_app, make_response
from extensions import db
from models.models import Department, Doctor, Patient, Appointment, DoctorAvailability, Treatment
import jwt
from functools import wraps
from flask import current_app
import json
from datetime import datetime, date, timedelta
import csv, io
from tasks import generate_patient_history_csv  # keep your existing task usage
# caching helpers
from cache import cache_data, clear_cache_for_pattern
from extensions import redis_client

bp = Blueprint('patient', __name__)

def patient_required(fn):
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
        if payload.get('role') != 'patient':
            return jsonify({'error': 'forbidden - patient only'}), 403
        try:
            user_id = int(payload.get('sub'))
        except (TypeError, ValueError):
            return jsonify({'error': 'invalid token payload'}), 401
        pat = Patient.query.filter_by(user_id=user_id).first()
        if not pat:
            return jsonify({'error': 'patient profile not found'}), 404
        request.patient = pat
        return fn(*args, **kwargs)
    return wrapper

# Public: list departments (cached)
@bp.route('/departments', methods=['GET'])
@cache_data('departments_list', timeout=300)
def list_departments():
    deps = Department.query.all()
    return jsonify([{'id': d.id, 'name': d.name, 'description': d.description} for d in deps]), 200



@bp.route('/doctors', methods=['GET'])
def list_doctors():
    dept = request.args.get('department_id', type=int)
    dept_key = dept if dept else "all"
    cache_key = f"doctors_dept:{dept_key}"

    # Try to read from Redis first
    try:
        if redis_client:
            raw = redis_client.get(cache_key)
            if raw:
                # raw should be JSON string (we stored JSON)
                try:
                    data = json.loads(raw)
                except Exception:
                    # fallback: return raw string as list
                    data = raw
                current_app.logger.info(f"CACHE HIT -> {cache_key}")
                return jsonify(data), 200
    except Exception as exc:
        current_app.logger.error(f"Redis read error for {cache_key}: {exc}")

    # Cache miss: query DB
    q = Doctor.query.filter_by(is_active=True)
    if dept:
        q = q.filter_by(specialization_id=dept)
    docs = q.all()

    data = [{
        'id': d.id,
        'name': d.name,
        'department': d.department.name if d.department else None,
        'experience': d.experience or 0,
        'email': d.email,
        'phone': d.phone
    } for d in docs]

    # Store JSON into Redis with TTL
    try:
        if redis_client:
            redis_client.setex(cache_key, 300, json.dumps(data, default=str, ensure_ascii=False))
            current_app.logger.info(f"Cached key -> {cache_key}")
    except Exception as exc:
        current_app.logger.error(f"Redis write error for {cache_key}: {exc}")

    return jsonify(data), 200


# doctor availability for next 7 days
@bp.route('/doctors/<int:doctor_id>/availability', methods=['GET'])
def doctor_availability(doctor_id):
    today = date.today()
    end = today + timedelta(days=7)
    avs = DoctorAvailability.query.filter(
        DoctorAvailability.doctor_id == doctor_id,
        DoctorAvailability.date >= today,
        DoctorAvailability.date <= end
    ).order_by(DoctorAvailability.date).all()
    return jsonify([a.to_dict() for a in avs]), 200

# Patient appointments
@bp.route('/appointments', methods=['GET','POST'])
@patient_required
def appointments():
    if request.method == 'GET':
        # use simple cache key per patient for list (helps UI snappy response)
        cache_key = f"appointments_patient:{request.patient.id}:list"
        try:
            if redis_client:
                raw = redis_client.get(cache_key)
                if raw:
                    import json
                    if isinstance(raw, bytes):
                        raw = raw.decode('utf-8')
                    data = json.loads(raw)
                    return jsonify(data), 200
        except Exception:
            pass

        appts = Appointment.query.filter_by(patient_id=request.patient.id).order_by(Appointment.date.desc(), Appointment.time.desc()).all()
        data = [a.to_dict() for a in appts]
        try:
            if redis_client:
                import json
                redis_client.setex(cache_key, 60, json.dumps(data, default=str, ensure_ascii=False))
        except Exception:
            pass
        return jsonify(data), 200

    # POST: book
    data = request.get_json() or {}
    doctor_id = data.get('doctor_id')
    date_str = data.get('date')
    time_str = data.get('time')
    if not doctor_id or not date_str or not time_str:
        return jsonify({'error': 'doctor_id,date,time required'}), 400
    try:
        d_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
        t_obj = datetime.strptime(time_str, '%H:%M').time()
    except Exception:
        return jsonify({'error': 'invalid date/time format'}), 400

    doc = Doctor.query.get(doctor_id)
    if not doc or not getattr(doc, 'is_active', True):
        return jsonify({'error': 'doctor not available'}), 400

    av = DoctorAvailability.query.filter_by(doctor_id=doctor_id, date=d_obj).first()
    if not av:
        return jsonify({'error': 'doctor not available on this date'}), 409

    def in_window(t, start, end):
        if not start or not end:
            return False
        return start <= t <= end

    if not (in_window(t_obj, av.morning_start, av.morning_end) or in_window(t_obj, av.evening_start, av.evening_end)):
        return jsonify({'error': 'time not within doctor availability'}), 409

    conflict = Appointment.query.filter_by(doctor_id=doctor_id, date=d_obj, time=t_obj, status='booked').first()
    if conflict:
        return jsonify({'error': 'slot not available'}), 409

    appt = Appointment(patient_id=request.patient.id, doctor_id=doctor_id, date=d_obj, time=t_obj, status='booked', paid=False, payment_method=None)
    db.session.add(appt)
    db.session.commit()

    # Invalidate caches for this patient & doctor
    try:
        clear_cache_for_pattern(f'appointments_patient:{request.patient.id}:*')
        clear_cache_for_pattern(f'appointments_doctor:{doctor_id}:*')
    except Exception:
        pass

    return jsonify({'message': 'appointment booked', 'appointment': appt.to_dict()}), 201

# Cancel appointment
@bp.route('/appointments/<int:appointment_id>/cancel', methods=['POST'])
@patient_required
def cancel_appointment(appointment_id):
    appt = Appointment.query.get_or_404(appointment_id)
    if appt.patient_id != request.patient.id:
        return jsonify({'error': 'not your appointment'}), 403
    appt.status = 'cancelled'
    db.session.commit()

    # invalidate caches
    try:
        clear_cache_for_pattern(f'appointments_patient:{request.patient.id}:*')
        clear_cache_for_pattern(f'appointments_doctor:{appt.doctor_id}:*')
    except Exception:
        pass

    return jsonify({'message': 'appointment cancelled'}), 200

# Export CSV
@bp.route('/export', methods=['GET'])
@patient_required
def export_csv():
    appts = Appointment.query.filter_by(patient_id=request.patient.id).order_by(Appointment.date.desc()).all()
    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow(['id','doctor','date','time','status','paid','payment_method'])
    for a in appts:
        cw.writerow([a.id, a.doctor.name if a.doctor else '', a.date.isoformat(), a.time.strftime('%H:%M'), a.status, 'yes' if a.paid else 'no', a.payment_method or ''])
    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = "attachment; filename=appointments.csv"
    output.headers["Content-type"] = "text/csv"
    return output

@bp.route('/pay', methods=['POST'])
@patient_required
def pay():
    data = request.get_json() or {}
    appt_id = data.get('appointment_id')
    amount = data.get('amount')
    if not appt_id or amount is None:
        return jsonify({'error': 'appointment_id and amount required'}), 400
    appt = Appointment.query.get_or_404(appt_id)
    if appt.patient_id != request.patient.id:
        return jsonify({'error': 'not your appointment'}), 403
    method = data.get('method') or 'online'
    appt.paid = True
    appt.payment_method = method
    db.session.commit()

    # invalidate caches
    try:
        clear_cache_for_pattern(f'appointments_patient:{request.patient.id}:*')
        clear_cache_for_pattern(f'appointments_doctor:{appt.doctor_id}:*')
    except Exception:
        pass

    return jsonify({'message': 'payment successful', 'appointment': appt.to_dict()}), 200

# Mark cash payment 
@bp.route('/pay/<int:appointment_id>/cash', methods=['POST'])
@patient_required
def pay_cash(appointment_id):
    appt = Appointment.query.get_or_404(appointment_id)
    if appt.patient_id != request.patient.id:
        return jsonify({'error': 'not your appointment'}), 403
    appt.paid = True
    appt.payment_method = 'cash'
    db.session.commit()

    # invalidate caches
    try:
        clear_cache_for_pattern(f'appointments_patient:{request.patient.id}:*')
        clear_cache_for_pattern(f'appointments_doctor:{appt.doctor_id}:*')
    except Exception:
        pass

    return jsonify({'message': 'payment marked as cash', 'appointment': appt.to_dict()}), 200

@bp.route('/appointments/<int:appointment_id>/treatment', methods=['GET'])
@patient_required
def patient_get_treatment(appointment_id):
    appt = Appointment.query.get_or_404(appointment_id)
    if appt.patient_id != request.patient.id:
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

@bp.route('/history/email', methods=['POST'])
@patient_required
def email_history_csv():
    patient = request.patient  # set by patient_required

    async_result = generate_patient_history_csv.delay(patient.name)

    try:
        clear_cache_for_pattern(f"patient_history_csv_{patient.name}*")
    except Exception:
        pass

    return jsonify({
        "message": "History generation requested",
        "task_id": async_result.id,
        "patient_id": patient.id,
        "patient_name": patient.name
    }), 202

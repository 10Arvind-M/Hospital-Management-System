import os
from flask import Flask, jsonify, request, current_app
from flask_cors import CORS
from extensions import db, migrate, create_redis_client

def create_app():
    app = Flask(__name__, instance_relative_config=True)
    base_dir = os.path.abspath(os.path.dirname(__file__))
    instance_dir = os.path.join(base_dir, 'instance')
    os.makedirs(instance_dir, exist_ok=True)

    db_path = os.path.join(instance_dir, 'hospital.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + db_path
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')
    app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY', 'dev-jwt-secret')
    app.config['REDIS_URL'] = os.environ.get('REDIS_URL', 'redis://127.0.0.1:6379/0')

    # init extensions
    db.init_app(app)
    migrate.init_app(app, db)

    # CORS for Vue frontend
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # prepare Redis client
    redis_client = create_redis_client(app.config['REDIS_URL'])
    app.redis_client = redis_client

    # register blueprints
    from routes import auth_routes, admin_routes, doctor_routes, patient_routes
    app.register_blueprint(auth_routes.bp, url_prefix='/api')
    app.register_blueprint(admin_routes.bp, url_prefix='/api/admin')
    app.register_blueprint(doctor_routes.bp, url_prefix='/api/doctor')
    app.register_blueprint(patient_routes.bp, url_prefix='/api/patient')

    # simple health check
    @app.route('/api/health')
    def health():
        r = app.redis_client is not None
        return jsonify({'ok': True, 'redis': bool(r)}), 200

    # debug logging of auth header
    @app.before_request
    def log_auth_header():
        hdr = request.headers.get('Authorization')
        if hdr:
            current_app.logger.debug("Auth header present (first 60 chars): %s", hdr[:60])
        else:
            current_app.logger.debug("No Authorization header present")

    with app.app_context():
        try:
            db.create_all()
        except Exception as e:
            app.logger.error("Error during db.create_all(): %s", e)

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)

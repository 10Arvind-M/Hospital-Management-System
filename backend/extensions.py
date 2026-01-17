import os
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from werkzeug.security import generate_password_hash, check_password_hash
import redis
from dotenv import load_dotenv

load_dotenv()

db = SQLAlchemy()
migrate = Migrate()

def hash_password(plain: str):
    return generate_password_hash(plain, method="pbkdf2:sha256", salt_length=16)

def verify_password(hashed: str, plain: str) -> bool:
    return check_password_hash(hashed, plain)

def create_redis_client(url: str):
    try:
        r = redis.from_url(url, decode_responses=True)
        r.ping()
        return r
    except Exception as exc:
        print("create_redis_client: cannot connect to redis:", exc)
        return None

REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")
redis_client = create_redis_client(REDIS_URL)

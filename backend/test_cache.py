import requests, os, time, json
REDIS_URL = os.getenv("REDIS_URL","redis://127.0.0.1:6379/0")
API = "http://127.0.0.1:5000/api/patient/doctors?department_id=2"
print("Calling API (expected cache MISS on first call)...")
t0 = time.time()
r = requests.get(API)
print("Status:", r.status_code, "len:", len(r.text), "time:", time.time()-t0)
print("Response sample:", r.text[:200])
import redis
rcli = redis.from_url(REDIS_URL, decode_responses=True)
key = "doctors_dept:2"
print("Redis KEYS contains:", key in rcli.keys("*"))
print("Redis GET:", rcli.get(key)[:200] if rcli.get(key) else None)
t0 = time.time()
r2 = requests.get(API)
print("Second call time:", time.time()-t0)

import json
import hashlib
from functools import wraps
from typing import Any, Callable, Optional
from extensions import redis_client


def _safe_serialize(obj: Any) -> str:
    try:
        return json.dumps(obj, default=lambda o: getattr(o, "to_dict", lambda: str(o))(), ensure_ascii=False)
    except Exception:
        # last resort: string representation
        return json.dumps({"__repr__": str(obj)})

def _safe_deserialize(value: Optional[bytes]) -> Any:
    if value is None:
        return None
    if isinstance(value, bytes):
        try:
            value = value.decode("utf-8")
        except Exception:
            value = value.decode("latin-1", errors="ignore")
    if isinstance(value, str):
        try:
            return json.loads(value)
        except Exception:
            return value
    return value


def make_cache_key(prefix: str, fn_name: str, args: tuple, kwargs: dict) -> str:
    try:
        payload = json.dumps({"args": args, "kwargs": kwargs}, default=str, sort_keys=True)
    except Exception:
        payload = str((args, kwargs))
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return f"{prefix}:{fn_name}:{digest}"

def make_entity_key(entity_type: str, entity_id: int) -> str:
    return f"{entity_type}:{entity_id}"


def cache_data(key_prefix: str, timeout: int = 300):
    def decorator(fn: Callable):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not redis_client:
                return fn(*args, **kwargs)

            key = make_cache_key(key_prefix, fn.__name__, args, kwargs)
            try:
                raw = redis_client.get(key)
                if raw is not None:
                    val = _safe_deserialize(raw)
                    return val
            except Exception:
                pass

            result = fn(*args, **kwargs)

            try:
                try:
                    payload = json.dumps(result, default=str, ensure_ascii=False)
                except Exception:
                    payload = _safe_serialize(result)
                redis_client.setex(key, timeout, payload)
            except Exception:
                pass

            return result
        return wrapper
    return decorator


def cache_entity(entity_type: str, entity_id: int, data: Any, timeout: int = 300):
    if not redis_client:
        return
    try:
        key = make_entity_key(entity_type, entity_id)
        try:
            payload = json.dumps(data, default=str, ensure_ascii=False)
        except Exception:
            payload = _safe_serialize(data)
        redis_client.setex(key, timeout, payload)
    except Exception:
        pass

def get_cached_entity(entity_type: str, entity_id: int):
    if not redis_client:
        return None
    try:
        raw = redis_client.get(make_entity_key(entity_type, entity_id))
        return _safe_deserialize(raw)
    except Exception:
        return None

def invalidate_entity_cache(entity_type: str, entity_id: int):
    if not redis_client:
        return
    try:
        redis_client.delete(make_entity_key(entity_type, entity_id))
    except Exception:
        pass

def clear_cache_for_pattern(pattern: str):
    if not redis_client:
        return
    try:
        for key in redis_client.scan_iter(pattern):
            try:
                redis_client.delete(key)
            except Exception:
                pass
    except Exception:
        pass

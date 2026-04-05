import re
from datetime import datetime, timezone
from peewee import CharField, DateTimeField, DoesNotExist
from app.database import BaseModel


class User(BaseModel):
    username = CharField(max_length=100, index=True)
    email = CharField(max_length=255, unique=True)
    created_at = DateTimeField(default=lambda: datetime.now(timezone.utc))

    class Meta:
        table_name = "users"

    @staticmethod
    def validate(data, partial=False):
        if not isinstance(data, dict):
            return False, "Request body must be a JSON object"
        if not partial:
            for f in ("username", "email"):
                if f not in data or not data[f]:
                    return False, f"'{f}' is required"
        if "username" in data:
            u = data["username"]
            if not isinstance(u, str) or not u.strip():
                return False, "'username' must be a non-empty string"
            if len(u.strip()) > 100:
                return False, "'username' must be 100 characters or fewer"
            if not re.match(r'^[a-zA-Z0-9_]+$', u.strip()):
                return False, "'username' must be alphanumeric (underscores allowed)"
        if "email" in data:
            e = data["email"]
            if not isinstance(e, str) or not e.strip():
                return False, "'email' must be a non-empty string"
            if "@" not in e or "." not in e.split("@")[-1]:
                return False, "'email' must be a valid email address"
        return True, None

    @classmethod
    def create_user(cls, data):
        ok, err = cls.validate(data)
        if not ok:
            raise ValueError(err)
        username = data["username"].strip()
        email = data["email"].strip().lower()
        if cls.select().where(cls.username == username).exists():
            raise ValueError("Username already taken")
        if cls.select().where(cls.email == email).exists():
            raise ValueError("Email already registered")
        return cls.create(username=username, email=email)

    @classmethod
    def get_or_none_by_id(cls, uid):
        try:
            return cls.get_by_id(uid)
        except DoesNotExist:
            return None
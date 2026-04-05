import string, random
from datetime import datetime, timezone
from urllib.parse import urlparse
from peewee import (
    CharField, BooleanField, DateTimeField,
    ForeignKeyField, DoesNotExist, IntegerField, fn,
)
from app.database import BaseModel
from app.models.user import User


class URL(BaseModel):
    user = ForeignKeyField(User, backref="urls", null=True, on_delete="SET NULL")
    short_code = CharField(max_length=20, unique=True, index=True)
    original_url = CharField(max_length=2048)
    title = CharField(max_length=255, default="")
    is_active = BooleanField(default=True)
    created_at = DateTimeField(default=lambda: datetime.now(timezone.utc))
    updated_at = DateTimeField(default=lambda: datetime.now(timezone.utc))

    class Meta:
        table_name = "urls"

    @staticmethod
    def validate_url(url):
        if not url or not isinstance(url, str):
            return False, "'url' is required and must be a string"
        url = url.strip()
        if len(url) > 2048:
            return False, "'url' must be 2048 characters or fewer"
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False, "'url' must use http or https"
        if not parsed.netloc or "." not in parsed.netloc:
            return False, "'url' must have a valid domain"
        return True, None

    @staticmethod
    def validate(data, partial=False):
        if not isinstance(data, dict):
            return False, "Request body must be a JSON object"
        if not partial:
            if "url" not in data or not data["url"]:
                return False, "'url' is required"
        if "url" in data:
            ok, err = URL.validate_url(data["url"])
            if not ok:
                return False, err
        if "title" in data:
            t = data["title"]
            if not isinstance(t, str):
                return False, "'title' must be a string"
            if len(t.strip()) > 255:
                return False, "'title' must be 255 characters or fewer"
        if "short_code" in data:
            sc = data["short_code"]
            if not isinstance(sc, str) or not sc.strip():
                return False, "'short_code' must be a non-empty string"
            if not sc.strip().isalnum():
                return False, "'short_code' must be alphanumeric"
            if len(sc.strip()) < 3 or len(sc.strip()) > 20:
                return False, "'short_code' must be between 3 and 20 characters"
        return True, None

    @classmethod
    def generate_short_code(cls, length=6):
        chars = string.ascii_letters + string.digits
        for _ in range(100):
            code = "".join(random.choices(chars, k=length))
            if not cls.select().where(cls.short_code == code).exists():
                return code
        raise ValueError("Could not generate unique short code")

    @classmethod
    def create_short(cls, data, user_id=None):
        ok, err = cls.validate(data)
        if not ok:
            raise ValueError(err)

        original_url = data["url"].strip()
        title = data.get("title", "").strip() if data.get("title") else ""
        custom_code = data.get("short_code")

        if custom_code:
            custom_code = custom_code.strip()
            if cls.select().where(cls.short_code == custom_code).exists():
                raise ValueError("Short code already taken")
            code = custom_code
        else:
            code = cls.generate_short_code()

        # Validate user exists if provided
        user = None
        if user_id:
            user = User.get_or_none_by_id(user_id)
            if not user:
                raise ValueError("User not found")

        return cls.create(
            user=user,
            short_code=code,
            original_url=original_url,
            title=title,
        )

    @classmethod
    def get_by_code(cls, code):
        try:
            entry = cls.get(cls.short_code == code)
            if not entry.is_active:
                return None
            return entry
        except DoesNotExist:
            return None

    @classmethod
    def get_active(cls, url_id):
        try:
            entry = cls.get_by_id(url_id)
            if not entry.is_active:
                return None
            return entry
        except DoesNotExist:
            return None

    def deactivate(self):
        URL.update(is_active=False, updated_at=datetime.now(timezone.utc)).where(URL.id == self.id).execute()
        self.is_active = False

    def update_url(self, data):
        ok, err = URL.validate(data, partial=True)
        if not ok:
            raise ValueError(err)
        fields = {}
        if "url" in data:
            fields["original_url"] = data["url"].strip()
        if "title" in data:
            fields["title"] = data["title"].strip() if data["title"] else ""
        if not fields:
            raise ValueError("No valid fields to update")
        fields["updated_at"] = datetime.now(timezone.utc)
        URL.update(**fields).where(URL.id == self.id).execute()
        updated = URL.get_by_id(self.id)
        for k, v in fields.items():
            setattr(self, k, getattr(updated, k))
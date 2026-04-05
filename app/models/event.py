from datetime import datetime, timezone
from peewee import CharField, DateTimeField, TextField, ForeignKeyField, DoesNotExist
from app.database import BaseModel
from app.models.user import User
from app.models.url import URL

VALID_EVENT_TYPES = ("created", "updated", "deleted")


class Event(BaseModel):
    url = ForeignKeyField(URL, backref="events", null=True, on_delete="SET NULL")
    user = ForeignKeyField(User, backref="events", null=True, on_delete="SET NULL")
    event_type = CharField(max_length=50)
    timestamp = DateTimeField(default=lambda: datetime.now(timezone.utc))
    details = TextField(default="")

    class Meta:
        table_name = "events"

    @staticmethod
    def validate(data):
        if not isinstance(data, dict):
            return False, "Request body must be a JSON object"
        if "event_type" not in data or not data["event_type"]:
            return False, "'event_type' is required"
        if data["event_type"] not in VALID_EVENT_TYPES:
            return False, f"'event_type' must be one of: {', '.join(VALID_EVENT_TYPES)}"
        if "url_id" not in data:
            return False, "'url_id' is required"
        return True, None

    @classmethod
    def create_event(cls, data):
        ok, err = cls.validate(data)
        if not ok:
            raise ValueError(err)

        # Validate url exists
        url_id = data["url_id"]
        try:
            url_obj = URL.get_by_id(url_id)
        except DoesNotExist:
            raise ValueError("URL not found")

        user_id = data.get("user_id")
        user_obj = None
        if user_id:
            user_obj = User.get_or_none_by_id(user_id)
            if not user_obj:
                raise ValueError("User not found")

        return cls.create(
            url=url_obj,
            user=user_obj,
            event_type=data["event_type"],
            details=data.get("details", ""),
        )
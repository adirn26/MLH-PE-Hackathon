from app.models.user import User
from app.models.url import URL
from app.models.event import Event

ALL_MODELS = [User, URL, Event]
__all__ = ["User", "URL", "Event", "ALL_MODELS"]

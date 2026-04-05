import pytest
from peewee import SqliteDatabase
from app import create_app
from app.database import db as app_db
from app.models import ALL_MODELS
from app.models.user import User
from app.models.url import URL
from app.models.event import Event

test_db = SqliteDatabase(":memory:")


@pytest.fixture(autouse=True)
def setup_db():
    app_db.initialize(test_db)
    test_db.connect()
    test_db.create_tables(ALL_MODELS)
    yield
    test_db.drop_tables(ALL_MODELS)
    test_db.close()


@pytest.fixture
def app():
    return create_app(testing=True)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def sample_user():
    return User.create(username="testuser", email="test@example.com")


@pytest.fixture
def sample_url(sample_user):
    return URL.create(user=sample_user, short_code="abc123",
                      original_url="https://example.com/long", title="Test Link")


@pytest.fixture
def sample_event(sample_url, sample_user):
    return Event.create(url=sample_url, user=sample_user, event_type="created", details='{"short_code":"abc123"}')

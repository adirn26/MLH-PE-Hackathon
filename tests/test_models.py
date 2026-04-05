import pytest
from app.models.user import User
from app.models.url import URL
from app.models.event import Event


class TestUserValidation:
    def test_valid(self):
        ok, _ = User.validate({"username": "alice", "email": "a@b.com"})
        assert ok

    def test_missing_username(self):
        ok, _ = User.validate({"email": "a@b.com"})
        assert not ok

    def test_missing_email(self):
        ok, _ = User.validate({"username": "alice"})
        assert not ok

    def test_empty_username(self):
        ok, _ = User.validate({"username": "", "email": "a@b.com"})
        assert not ok

    def test_username_special_chars(self):
        ok, err = User.validate({"username": "bad user!", "email": "a@b.com"})
        assert not ok and "alphanumeric" in err

    def test_invalid_email(self):
        ok, _ = User.validate({"username": "alice", "email": "notanemail"})
        assert not ok

    def test_username_too_long(self):
        ok, _ = User.validate({"username": "a" * 101, "email": "a@b.com"})
        assert not ok


class TestUserCreate:
    def test_create_valid(self):
        u = User.create_user({"username": "alice", "email": "a@b.com"})
        assert u.id and u.username == "alice" and u.email == "a@b.com"

    def test_duplicate_username(self, sample_user):
        with pytest.raises(ValueError, match="Username already taken"):
            User.create_user({"username": "testuser", "email": "other@b.com"})

    def test_duplicate_email(self, sample_user):
        with pytest.raises(ValueError, match="Email already registered"):
            User.create_user({"username": "other", "email": "test@example.com"})


class TestURLValidation:
    def test_valid_https(self):
        ok, _ = URL.validate_url("https://example.com")
        assert ok

    def test_valid_http(self):
        ok, _ = URL.validate_url("http://example.com/path?q=1")
        assert ok

    def test_empty(self):
        ok, _ = URL.validate_url("")
        assert not ok

    def test_none(self):
        ok, _ = URL.validate_url(None)
        assert not ok

    def test_ftp(self):
        ok, _ = URL.validate_url("ftp://files.com/data")
        assert not ok

    def test_no_scheme(self):
        ok, _ = URL.validate_url("example.com")
        assert not ok

    def test_javascript(self):
        ok, _ = URL.validate_url("javascript:alert(1)")
        assert not ok

    def test_too_long(self):
        ok, _ = URL.validate_url("https://example.com/" + "a" * 2040)
        assert not ok

    def test_no_tld(self):
        ok, _ = URL.validate_url("https://localhost")
        assert not ok


class TestURLCreate:
    def test_create_valid(self, sample_user):
        url = URL.create_short({"url": "https://example.com"}, user_id=sample_user.id)
        assert url.id and len(url.short_code) == 6 and url.is_active

    def test_create_custom_code(self, sample_user):
        url = URL.create_short({"url": "https://example.com", "short_code": "mycode"}, user_id=sample_user.id)
        assert url.short_code == "mycode"

    def test_create_with_title(self, sample_user):
        url = URL.create_short({"url": "https://example.com", "title": "My Link"}, user_id=sample_user.id)
        assert url.title == "My Link"

    def test_invalid_url_raises(self):
        with pytest.raises(ValueError):
            URL.create_short({"url": "not-a-url"})

    def test_duplicate_code_raises(self, sample_url):
        with pytest.raises(ValueError, match="already taken"):
            URL.create_short({"url": "https://other.com", "short_code": "abc123"})

    def test_invalid_user_raises(self):
        with pytest.raises(ValueError, match="User not found"):
            URL.create_short({"url": "https://example.com"}, user_id=9999)

    def test_short_code_too_short(self):
        with pytest.raises(ValueError):
            URL.create_short({"url": "https://example.com", "short_code": "ab"})

    def test_short_code_non_alnum(self):
        with pytest.raises(ValueError):
            URL.create_short({"url": "https://example.com", "short_code": "my-code!"})


class TestURLGetByCode:
    def test_existing(self, sample_url):
        assert URL.get_by_code("abc123") is not None

    def test_nonexistent(self):
        assert URL.get_by_code("nope99") is None

    def test_inactive(self, sample_url):
        sample_url.deactivate()
        assert URL.get_by_code("abc123") is None


class TestURLDeactivate:
    def test_deactivate(self, sample_url):
        sample_url.deactivate()
        assert not sample_url.is_active
        assert URL.get_active(sample_url.id) is None


class TestURLUpdate:
    def test_update_url(self, sample_url):
        sample_url.update_url({"url": "https://new.com"})
        assert URL.get_by_id(sample_url.id).original_url == "https://new.com"

    def test_update_title(self, sample_url):
        sample_url.update_url({"title": "New Title"})
        assert URL.get_by_id(sample_url.id).title == "New Title"

    def test_update_invalid(self, sample_url):
        with pytest.raises(ValueError):
            sample_url.update_url({"url": "bad"})

    def test_update_empty(self, sample_url):
        with pytest.raises(ValueError, match="No valid fields"):
            sample_url.update_url({})


class TestEventValidation:
    def test_valid(self):
        ok, _ = Event.validate({"event_type": "created", "url_id": 1})
        assert ok

    def test_missing_type(self):
        ok, _ = Event.validate({"url_id": 1})
        assert not ok

    def test_invalid_type(self):
        ok, err = Event.validate({"event_type": "clicked", "url_id": 1})
        assert not ok and "must be one of" in err

    def test_missing_url_id(self):
        ok, _ = Event.validate({"event_type": "created"})
        assert not ok


class TestEventCreate:
    def test_create_valid(self, sample_url, sample_user):
        e = Event.create_event({"event_type": "updated", "url_id": sample_url.id, "user_id": sample_user.id})
        assert e.id and e.event_type == "updated"

    def test_invalid_url(self, sample_user):
        with pytest.raises(ValueError, match="URL not found"):
            Event.create_event({"event_type": "created", "url_id": 9999})

    def test_invalid_user(self, sample_url):
        with pytest.raises(ValueError, match="User not found"):
            Event.create_event({"event_type": "created", "url_id": sample_url.id, "user_id": 9999})

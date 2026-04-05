import pytest
from app.models.url import URL
from app.models.user import User


class TestHealth:
    def test_ok(self, client):
        assert client.get("/health").status_code == 200

class TestMetrics:
    def test_returns_data(self, client):
        client.get("/health")
        r = client.get("/metrics")
        assert r.status_code == 200
        assert "requests_total" in r.get_json()


class TestShorten:
    def test_valid(self, client, sample_user):
        r = client.post("/shorten", json={"url": "https://example.com/page", "user_id": sample_user.id})
        assert r.status_code == 201
        d = r.get_json()
        assert "short_code" in d and d["original_url"] == "https://example.com/page"

    def test_with_title(self, client, sample_user):
        r = client.post("/shorten", json={"url": "https://example.com", "title": "My Link", "user_id": sample_user.id})
        assert r.status_code == 201 and r.get_json()["title"] == "My Link"

    def test_custom_code(self, client, sample_user):
        r = client.post("/shorten", json={"url": "https://example.com", "short_code": "custom1", "user_id": sample_user.id})
        assert r.status_code == 201 and r.get_json()["short_code"] == "custom1"

    def test_missing_url(self, client):
        assert client.post("/shorten", json={}).status_code == 400

    def test_invalid_url(self, client):
        assert client.post("/shorten", json={"url": "bad"}).status_code == 400

    def test_empty_url(self, client):
        assert client.post("/shorten", json={"url": ""}).status_code == 400

    def test_non_json(self, client):
        assert client.post("/shorten", data="x", content_type="text/plain").status_code == 400

    def test_duplicate_code(self, client, sample_url):
        r = client.post("/shorten", json={"url": "https://other.com", "short_code": "abc123"})
        assert r.status_code == 400

    def test_invalid_user(self, client):
        r = client.post("/shorten", json={"url": "https://example.com", "user_id": 9999})
        assert r.status_code == 400


class TestRedirect:
    def test_valid(self, client, sample_url):
        r = client.get("/abc123")
        assert r.status_code == 302 and r.headers["Location"] == "https://example.com/long"

    def test_not_found(self, client):
        assert client.get("/nope99").status_code == 404

    def test_deactivated(self, client, sample_url):
        sample_url.deactivate()
        assert client.get("/abc123").status_code == 404


class TestListURLs:
    def test_empty(self, client):
        assert client.get("/urls").get_json()["total"] == 0

    def test_with_data(self, client, sample_url):
        assert client.get("/urls").get_json()["total"] == 1

    def test_filter_user(self, client, sample_url, sample_user):
        r = client.get(f"/urls?user_id={sample_user.id}")
        assert r.get_json()["total"] == 1

    def test_excludes_inactive(self, client, sample_url):
        sample_url.deactivate()
        assert client.get("/urls").get_json()["total"] == 0

    def test_pagination(self, client, sample_url):
        r = client.get("/urls?page=1&per_page=5")
        assert r.status_code == 200

    def test_invalid_page(self, client):
        assert client.get("/urls?page=abc").status_code == 400

    def test_negative_page(self, client):
        assert client.get("/urls?page=-1").status_code == 400


class TestGetURL:
    def test_existing(self, client, sample_url):
        r = client.get(f"/urls/{sample_url.id}")
        assert r.status_code == 200 and r.get_json()["short_code"] == "abc123"

    def test_not_found(self, client):
        assert client.get("/urls/9999").status_code == 404

    def test_deactivated(self, client, sample_url):
        sample_url.deactivate()
        assert client.get(f"/urls/{sample_url.id}").status_code == 404


class TestUpdateURL:
    def test_update_url(self, client, sample_url):
        r = client.put(f"/urls/{sample_url.id}", json={"url": "https://new.com"})
        assert r.status_code == 200 and r.get_json()["original_url"] == "https://new.com"

    def test_update_title(self, client, sample_url):
        r = client.put(f"/urls/{sample_url.id}", json={"title": "New"})
        assert r.status_code == 200 and r.get_json()["title"] == "New"

    def test_invalid(self, client, sample_url):
        assert client.put(f"/urls/{sample_url.id}", json={"url": "bad"}).status_code == 400

    def test_not_found(self, client):
        assert client.put("/urls/9999", json={"url": "https://x.com"}).status_code == 404

    def test_deactivated(self, client, sample_url):
        sample_url.deactivate()
        assert client.put(f"/urls/{sample_url.id}", json={"url": "https://x.com"}).status_code == 404

    def test_empty(self, client, sample_url):
        assert client.put(f"/urls/{sample_url.id}", json={}).status_code == 400

    def test_non_json(self, client, sample_url):
        assert client.put(f"/urls/{sample_url.id}", data="x", content_type="text/plain").status_code == 400


class TestDeleteURL:
    def test_delete(self, client, sample_url):
        r = client.delete(f"/urls/{sample_url.id}")
        assert r.status_code == 200
        assert URL.get_by_id(sample_url.id).is_active is False

    def test_not_found(self, client):
        assert client.delete("/urls/9999").status_code == 404

    def test_delete_twice(self, client, sample_url):
        client.delete(f"/urls/{sample_url.id}")
        assert client.delete(f"/urls/{sample_url.id}").status_code == 404


class TestURLStats:
    def test_stats(self, client, sample_url):
        r = client.get("/urls/stats")
        assert r.status_code == 200 and r.get_json()["total_urls"] == 1


class TestUsers:
    def test_create(self, client):
        r = client.post("/users", json={"username": "alice", "email": "a@b.com"})
        assert r.status_code == 201 and r.get_json()["username"] == "alice"

    def test_create_dup_username(self, client, sample_user):
        r = client.post("/users", json={"username": "testuser", "email": "x@b.com"})
        assert r.status_code == 400

    def test_create_dup_email(self, client, sample_user):
        r = client.post("/users", json={"username": "other", "email": "test@example.com"})
        assert r.status_code == 400

    def test_create_invalid(self, client):
        assert client.post("/users", json={"username": ""}).status_code == 400

    def test_list(self, client, sample_user):
        r = client.get("/users")
        assert r.status_code == 200 and r.get_json()["total"] == 1

    def test_get(self, client, sample_user):
        r = client.get(f"/users/{sample_user.id}")
        assert r.status_code == 200 and r.get_json()["username"] == "testuser"

    def test_get_not_found(self, client):
        assert client.get("/users/9999").status_code == 404


class TestEvents:
    def test_list(self, client, sample_event):
        r = client.get("/events")
        assert r.status_code == 200 and r.get_json()["total"] == 1

    def test_filter_type(self, client, sample_event):
        r = client.get("/events?event_type=created")
        assert r.get_json()["total"] == 1

    def test_filter_url(self, client, sample_event, sample_url):
        r = client.get(f"/events?url_id={sample_url.id}")
        assert r.get_json()["total"] == 1


class TestErrorHandlers:
    def test_404_json(self, client):
        # Use a multi-segment path so it doesn't match /<short_code>
        r = client.get("/this/route/does/not/exist")
        assert r.status_code == 404 and "error" in r.get_json()

    def test_405_json(self, client):
        r = client.patch("/health")
        assert r.status_code == 405 and "error" in r.get_json()
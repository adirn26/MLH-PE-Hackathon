"""Load testing for URL Shortener.

  Bronze (50):   locust -f scripts/locustfile.py --users 50 --spawn-rate 10 --run-time 30s --headless --host http://localhost
  Silver (200):  locust -f scripts/locustfile.py --users 200 --spawn-rate 20 --run-time 60s --headless --host http://localhost
  Gold (500):    locust -f scripts/locustfile.py --users 500 --spawn-rate 50 --run-time 60s --headless --host http://localhost
"""
import random, string
from locust import HttpUser, task, between


class URLShortenerUser(HttpUser):
    wait_time = between(0.1, 0.5)

    @task(5)
    def list_urls(self):
        self.client.get("/urls")

    @task(3)
    def list_urls_filtered(self):
        self.client.get(f"/urls?user_id={random.randint(1, 400)}")

    @task(2)
    def get_url(self):
        self.client.get(f"/urls/{random.randint(1, 2000)}", name="/urls/[id]")

    @task(2)
    def redirect(self):
        codes = ["zpZzAS", "qDHL3o", "Iwnl5f", "UxXRTr", "CjI8gP"]
        self.client.get(f"/{random.choice(codes)}", name="/[short_code]", allow_redirects=False)

    @task(1)
    def create_url(self):
        code = "".join(random.choices(string.ascii_letters + string.digits, k=6))
        self.client.post("/shorten", json={
            "url": f"https://example.com/load-test/{code}",
            "title": f"Load Test {code}",
            "user_id": random.randint(1, 400),
        })

    @task(1)
    def get_stats(self):
        self.client.get("/urls/stats")

    @task(1)
    def list_events(self):
        self.client.get("/events?per_page=10")

    @task(1)
    def health(self):
        self.client.get("/health")

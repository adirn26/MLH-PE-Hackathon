"""Seed the database from the hackathon CSV files.

Usage:
  uv run python scripts/seed.py data/users.csv data/urls.csv data/events.csv
  
  Or with defaults (looks for files in data/ directory):
  uv run python scripts/seed.py
"""
import csv, sys, os, json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.database import db
from app.models import ALL_MODELS
from app.models.user import User
from app.models.url import URL
from app.models.event import Event
from peewee import chunked


def load_users(filepath):
    with open(filepath, newline="") as f:
        rows = []
        for row in csv.DictReader(f):
            rows.append({
                "id": int(row["id"]),
                "username": row["username"].strip(),
                "email": row["email"].strip(),
                "created_at": row["created_at"],
            })
    with db.atomic():
        for batch in chunked(rows, 100):
            User.insert_many(batch).execute()
    print(f"  Seeded {len(rows)} users")


def load_urls(filepath):
    with open(filepath, newline="") as f:
        rows = []
        for row in csv.DictReader(f):
            rows.append({
                "id": int(row["id"]),
                "user_id": int(row["user_id"]) if row.get("user_id") else None,
                "short_code": row["short_code"].strip(),
                "original_url": row["original_url"].strip(),
                "title": row.get("title", "").strip(),
                "is_active": row.get("is_active", "True").strip() == "True",
                "created_at": row["created_at"],
                "updated_at": row.get("updated_at", row["created_at"]),
            })
    with db.atomic():
        for batch in chunked(rows, 100):
            URL.insert_many(batch).execute()
    print(f"  Seeded {len(rows)} urls")


def load_events(filepath):
    with open(filepath, newline="") as f:
        rows = []
        for row in csv.DictReader(f):
            rows.append({
                "id": int(row["id"]),
                "url_id": int(row["url_id"]) if row.get("url_id") else None,
                "user_id": int(row["user_id"]) if row.get("user_id") else None,
                "event_type": row["event_type"].strip(),
                "timestamp": row["timestamp"],
                "details": row.get("details", ""),
            })
    with db.atomic():
        for batch in chunked(rows, 100):
            Event.insert_many(batch).execute()
    print(f"  Seeded {len(rows)} events")


def main():
    if len(sys.argv) == 4:
        users_csv, urls_csv, events_csv = sys.argv[1], sys.argv[2], sys.argv[3]
    else:
        data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
        users_csv = os.path.join(data_dir, "users.csv")
        urls_csv = os.path.join(data_dir, "urls.csv")
        events_csv = os.path.join(data_dir, "events.csv")

    app = create_app()
    with app.app_context():
        db.connect(reuse_if_open=True)

        # Drop and recreate for clean seed (idempotent)
        print("Dropping existing tables...")
        db.drop_tables(ALL_MODELS, safe=True)
        db.create_tables(ALL_MODELS)

        print("Seeding database...")
        load_users(users_csv)
        load_urls(urls_csv)
        load_events(events_csv)
        print("Done!")


if __name__ == "__main__":
    main()

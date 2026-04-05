import os
from peewee import DatabaseProxy, Model, AutoField
from playhouse.db_url import connect

db = DatabaseProxy()


class BaseModel(Model):
    id = AutoField()

    class Meta:
        database = db


def init_db(app):
    database_url = os.environ.get("DATABASE_URL", "postgresql://localhost:5432/hackathon_db")
    database = connect(database_url)
    db.initialize(database)

    @app.before_request
    def _db_connect():
        if db.is_closed():
            db.connect()

    @app.teardown_appcontext
    def _db_close(exc):
        if not db.is_closed():
            db.close()

    return database

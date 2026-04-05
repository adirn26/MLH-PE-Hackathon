from app import create_app
from app.database import db
from app.models import ALL_MODELS

app = create_app()

with app.app_context():
    db.connect(reuse_if_open=True)
    db.create_tables(ALL_MODELS, safe=True)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

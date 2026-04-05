import logging, os, json
from datetime import datetime, timezone
from flask import Flask, jsonify
from app.database import init_db
from app.routes import register_routes
from app.metrics import setup_metrics_middleware


class JSONFormatter(logging.Formatter):
    def format(self, record):
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info and record.exc_info[0]:
            entry["exception"] = self.formatException(record.exc_info)
        for key in ("url_id", "short_code", "method", "path", "status"):
            if hasattr(record, key):
                entry[key] = getattr(record, key)
        return json.dumps(entry)


def create_app(testing=False):
    app = Flask(__name__)
    app.config["TESTING"] = testing
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret")

    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    logging.root.handlers = [handler]
    logging.root.setLevel(logging.INFO)

    if not testing:
        init_db(app)

    register_routes(app)
    setup_metrics_middleware(app)

    @app.after_request
    def log_req(response):
        from flask import request as req
        if req.path not in ("/health", "/metrics"):
            logging.getLogger(__name__).info("request.completed", extra={"method": req.method, "path": req.path, "status": response.status_code})
        return response

    @app.errorhandler(400)
    def e400(e):
        return jsonify({"error": "Bad request", "details": str(e)}), 400

    @app.errorhandler(404)
    def e404(e):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(405)
    def e405(e):
        return jsonify({"error": "Method not allowed"}), 405

    @app.errorhandler(500)
    def e500(e):
        return jsonify({"error": "Internal server error"}), 500

    @app.errorhandler(Exception)
    def eall(e):
        logging.getLogger(__name__).exception("unhandled_exception")
        return jsonify({"error": "An unexpected error occurred"}), 500

    return app

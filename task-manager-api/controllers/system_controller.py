from flask import current_app, jsonify
from utils.helpers import format_date, utc_now


class SystemController:
    @staticmethod
    def health():
        return jsonify({"status": "ok", "timestamp": format_date(utc_now())}), 200

    @staticmethod
    def index():
        return (
            jsonify(
                {
                    "message": "Task Manager API",
                    "version": current_app.config["API_VERSION"],
                }
            ),
            200,
        )

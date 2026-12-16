from flask import Blueprint
from controllers import ReportController

report_bp = Blueprint("reports", __name__)

report_bp.add_url_rule(
    "/reports/summary",
    "summary_report",
    ReportController.summary_report,
    methods=["GET"],
)
report_bp.add_url_rule(
    "/reports/user/<int:user_id>",
    "user_report",
    ReportController.user_report,
    methods=["GET"],
)

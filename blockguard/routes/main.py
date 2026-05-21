"""
BlockGuard Main Routes Blueprint.

Handles non-API routes: primarily the single-page application entry point.
"""
from flask import Blueprint, render_template

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Serve the BlockGuard single-page application.

    Returns:
        Rendered index.html template.
    """
    return render_template("index.html")

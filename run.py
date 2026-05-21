"""
BlockGuard AI Suite — Application Entry Point.

Run this file to start the development server:
    $ python run.py

For production, use a WSGI server:
    $ gunicorn "blockguard:create_app()" --bind 0.0.0.0:5000
"""
import os
from blockguard import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)

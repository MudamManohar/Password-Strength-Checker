"""
main/webapp.py
==============
Flask front-end for the Password Strength Checker, and the WSGI entrypoint
used by Vercel (``app`` is the object Vercel's Python runtime looks for).

The desktop Tkinter application (``desktop.py``) remains the primary
deliverable; this module only exposes the *same* :class:`PasswordAnalyzer`
over HTTP so the project can also be demonstrated in a browser.

Local run:      python main/webapp.py     ->  http://127.0.0.1:5000
Deployment:     Vercel, configured in ``vercel.json``
Requires Flask:  pip install -r requirements.txt

The password is analysed in memory and is never logged or written to disk.
"""

from __future__ import annotations

import os
import sys

# --------------------------------------------------------------------------
# Import path bootstrap.
# --------------------------------------------------------------------------
# Locally the project root is the working directory, so ``import
# password_checker`` just works. On Vercel this file is the entrypoint and the
# interpreter is started inside ``main/``, so the root (one level up) has to be
# added to sys.path before the package can be imported.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from flask import Flask, jsonify, render_template, request  # noqa: E402

from password_checker.strength import PasswordAnalyzer  # noqa: E402

# Templates and static files live in the project root, not next to this module,
# so their locations are passed explicitly. Without this Flask would look for
# ``main/templates`` and return 500s in production.
app = Flask(
    __name__,
    template_folder=os.path.join(PROJECT_ROOT, "templates"),
    static_folder=os.path.join(PROJECT_ROOT, "static"),
)

analyzer = PasswordAnalyzer()          # one shared, stateless analyser

# Refuse to analyse absurdly large payloads instead of tying up the worker.
MAX_PASSWORD_LENGTH = 512


def report_to_dict(password: str) -> dict:
    """Serialise a :class:`PasswordReport` into JSON-friendly data."""
    report = analyzer.analyse(password)
    return {
        "score": report.score,
        "level": report.level.value,
        "colour": report.level.colour,
        "length": report.password_length,
        "passed": report.passed_count,
        "total": report.total_criteria,
        "entropy": report.entropy_bits,
        "penalty": report.penalty_points,
        "is_common": report.is_common,
        "criteria": [
            {"key": c.key, "label": c.label, "passed": c.passed}
            for c in report.criteria
        ],
        "suggestions": list(report.suggestions),
        "explanations": list(report.explanations),
    }


@app.get("/")
def index():
    """Render the single-page interface."""
    return render_template("index.html")


@app.get("/healthz")
def healthz():
    """Cheap health check for uptime monitors and deployment smoke tests."""
    return jsonify({"status": "ok"}), 200


@app.post("/api/analyse")
def analyse():
    """Analyse a password posted as JSON and return the report.

    Every failure mode returns JSON with an ``error`` field and a sensible HTTP
    status, so the JavaScript layer never has to parse an HTML error page.
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Expected a JSON object with a 'password' field."}), 400

    password = payload.get("password", "")
    if password is None:
        password = ""
    if not isinstance(password, str):
        return jsonify({"error": "'password' must be a string."}), 400
    if len(password) > MAX_PASSWORD_LENGTH:
        return jsonify({"error": f"Password longer than {MAX_PASSWORD_LENGTH} characters."}), 413

    try:
        return jsonify(report_to_dict(password))
    except Exception as exc:                       # noqa: BLE001 - return JSON, not HTML
        app.logger.exception("analysis failed")
        return jsonify({"error": f"Analysis failed: {exc}"}), 500


@app.errorhandler(404)
def not_found(_error):
    return jsonify({"error": "Not found"}), 404


if __name__ == "__main__":
    print("Password Strength Checker running at http://127.0.0.1:5000")
    print("Press Ctrl+C to stop.")
    app.run(host="127.0.0.1", port=5000, debug=False)

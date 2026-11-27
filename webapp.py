"""
webapp.py
=========
Optional browser front-end for the Password Strength Checker.

The desktop Tkinter application (``main.py``) remains the primary deliverable;
this module only exposes the *same* :class:`PasswordAnalyzer` over HTTP so the
project can also be demonstrated in a browser.

Run with:
    python webapp.py

Then open http://127.0.0.1:5000

Requires Flask (``pip install flask``). The password is analysed in memory and
is never logged or written to disk.
"""

from __future__ import annotations

from flask import Flask, jsonify, render_template, request

from password_checker.strength import PasswordAnalyzer

app = Flask(__name__)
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

"""
REST API + simple web page for the Translation Service
Run:  python web/app.py   then open http://127.0.0.1:5000
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS

import config
from core.translator import TranslationEngine

app = Flask(__name__)
CORS(app)
translator = TranslationEngine()


@app.route("/")
def home():
    return render_template("index.html", languages=config.LANGUAGES)


@app.route("/api/translate", methods=["POST"])
def api_translate():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "")
    if len(text) > config.MAX_CHARS:
        return jsonify({"success": False, "error": f"Text too long (max {config.MAX_CHARS} characters)."}), 400
    result = translator.translate(text, data.get("source", "auto"), data.get("target", "en"))
    return jsonify(result), (200 if result.get("success") else 502)


@app.route("/api/detect", methods=["POST"])
def api_detect():
    data = request.get_json(silent=True) or {}
    return jsonify({"detected_language": translator.detect_language(data.get("text", ""))})


@app.route("/api/languages", methods=["GET"])
def api_languages():
    return jsonify(config.LANGUAGES)


if __name__ == "__main__":
    app.run(host=config.WEB_HOST, port=config.WEB_PORT, debug=False)

# middleware.py
import time
from functools import wraps
from flask import request, jsonify, g
import logging
from config import API_KEY, MAX_TEXT_LENGTH, LOG_FILE

# Configuration du logging
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

def auth_middleware(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        api_key = request.headers.get('X-API-Key')
        if not api_key or api_key != API_KEY:
            return jsonify({"error": "Clé API manquante ou invalide"}), 401
        return f(*args, **kwargs)
    return decorated_function

def validation_middleware(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        data = request.get_json()
        text = data.get("text", "").strip()
        if not text:
            return jsonify({"error": "Le texte ne peut pas être vide"}), 400
        if len(text) > MAX_TEXT_LENGTH:
            return jsonify({"error": f"Le texte dépasse la limite ({MAX_TEXT_LENGTH} caractères)"}), 400
        g.text = text  # Stocke le texte validé pour la route
        return f(*args, **kwargs)
    return decorated_function

def logging_middleware(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        text_preview = g.text[:50].replace('\n', ' ') if hasattr(g, 'text') else "N/A"
        logging.info(f"Requête reçue de {request.remote_addr} | Texte: \"{text_preview}...\"")
        return f(*args, **kwargs)
    return decorated_function
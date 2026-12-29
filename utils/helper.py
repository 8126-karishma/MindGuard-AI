"""
Helper utilities for Student Mental Health AI
"""
import os
import re
from werkzeug.utils import secure_filename

ALLOWED_AUDIO = {'wav', 'mp3', 'ogg', 'flac', 'm4a', 'webm'}


def allowed_audio(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_AUDIO


def save_upload(file, upload_folder: str) -> str:
    """Save an uploaded file and return the saved filepath."""
    os.makedirs(upload_folder, exist_ok=True)
    filename = secure_filename(file.filename)
    if not filename:
        raise ValueError("Invalid filename")
    filepath = os.path.join(upload_folder, filename)
    file.save(filepath)
    return filepath


def risk_badge_class(risk_level: str) -> str:
    return {
        'Low Risk': 'success',
        'Medium Risk': 'warning',
        'High Risk': 'danger'
    }.get(risk_level, 'secondary')


def emotion_icon(emotion: str) -> str:
    return {
        'Happy': 'fa-smile',
        'Sad': 'fa-sad-tear',
        'Stress': 'fa-tired',
        'Anxiety': 'fa-meh-rolling-eyes',
        'Angry': 'fa-angry',
        'Fear': 'fa-grimace',
        'Neutral': 'fa-meh',
    }.get(emotion, 'fa-question-circle')


def validate_registration(username, email, password, confirm):
    errors = []
    if not username or len(username) < 3:
        errors.append("Username must be at least 3 characters.")
    if not re.match(r'^[\w.@+-]+$', username):
        errors.append("Username contains invalid characters.")
    if not email or '@' not in email:
        errors.append("Enter a valid email address.")
    if not password or len(password) < 6:
        errors.append("Password must be at least 6 characters.")
    if password != confirm:
        errors.append("Passwords do not match.")
    return errors


def paginate(items: list, page: int, per_page: int) -> dict:
    total = len(items)
    start = (page - 1) * per_page
    end = start + per_page
    return {
        'items': items[start:end],
        'page': page,
        'per_page': per_page,
        'total': total,
        'pages': max(1, (total + per_page - 1) // per_page),
        'has_prev': page > 1,
        'has_next': end < total
    }
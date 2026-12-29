"""
User model for Student Mental Health AI
"""
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime


class User(UserMixin):
    """User model representing system users (admin / student)."""

    def __init__(self, id, username, email, password_hash, role='student',
                 full_name=None, department=None, year=None, created_at=None):
        self.id = id
        self.username = username
        self.email = email
        self.password_hash = password_hash
        self.role = role
        self.full_name = full_name or username
        self.department = department or ''
        self.year = year or 1
        self.created_at = created_at or datetime.utcnow()

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        return self.role == 'admin'

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'full_name': self.full_name,
            'department': self.department,
            'year': self.year,
            'created_at': str(self.created_at)
        }

    def __repr__(self):
        return f'<User {self.username}>'
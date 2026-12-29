"""
Alert model for Student Mental Health AI
"""
from datetime import datetime


class Alert:
    """System alert for high-risk students."""

    SEVERITIES = ['Low', 'Medium', 'High', 'Critical']
    STATUSES = ['unread', 'read', 'resolved']

    def __init__(self, id, student_id, message, severity,
                 status='unread', created_at=None):
        self.id = id
        self.student_id = student_id
        self.message = message
        self.severity = severity
        self.status = status
        self.created_at = created_at or datetime.utcnow()

    def to_dict(self):
        return {
            'id': self.id,
            'student_id': self.student_id,
            'message': self.message,
            'severity': self.severity,
            'status': self.status,
            'created_at': str(self.created_at)
        }

    def __repr__(self):
        return f'<Alert id={self.id} severity={self.severity} status={self.status}>'
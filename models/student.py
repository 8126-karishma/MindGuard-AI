"""
Student model for Student Mental Health AI
"""
from datetime import datetime


class Student:
    """Student profile model linked to a user account."""

    def __init__(self, id, user_id, age=None, gender=None, semester=None,
                 attendance=0.0, cgpa=0.0, stress_level=0,
                 sleep_hours=0.0, social_activity=0):
        self.id = id
        self.user_id = user_id
        self.age = age or 18
        self.gender = gender or 'Not Specified'
        self.semester = semester or 1
        self.attendance = attendance
        self.cgpa = cgpa
        self.stress_level = stress_level
        self.sleep_hours = sleep_hours
        self.social_activity = social_activity

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'age': self.age,
            'gender': self.gender,
            'semester': self.semester,
            'attendance': self.attendance,
            'cgpa': self.cgpa,
            'stress_level': self.stress_level,
            'sleep_hours': self.sleep_hours,
            'social_activity': self.social_activity
        }

    def __repr__(self):
        return f'<Student id={self.id} user_id={self.user_id}>'
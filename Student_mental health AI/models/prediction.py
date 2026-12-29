"""
Prediction model for Student Mental Health AI
"""
from datetime import datetime


class Prediction:
    """Stores emotion prediction results for a student."""

    RISK_LEVELS = ['Low Risk', 'Medium Risk', 'High Risk']
    EMOTIONS = ['Happy', 'Sad', 'Stress', 'Anxiety', 'Angry', 'Neutral', 'Fear']

    def __init__(self, id, student_id, prediction_type, final_emotion,
                 risk_level, confidence_score, text_emotion=None,
                 speech_emotion=None, behavior_emotion=None,
                 input_text=None, recommendations=None, created_at=None):
        self.id = id
        self.student_id = student_id
        self.prediction_type = prediction_type
        self.text_emotion = text_emotion
        self.speech_emotion = speech_emotion
        self.behavior_emotion = behavior_emotion
        self.final_emotion = final_emotion
        self.risk_level = risk_level
        self.confidence_score = confidence_score
        self.input_text = input_text
        self.recommendations = recommendations
        self.created_at = created_at or datetime.utcnow()

    def to_dict(self):
        return {
            'id': self.id,
            'student_id': self.student_id,
            'prediction_type': self.prediction_type,
            'text_emotion': self.text_emotion,
            'speech_emotion': self.speech_emotion,
            'behavior_emotion': self.behavior_emotion,
            'final_emotion': self.final_emotion,
            'risk_level': self.risk_level,
            'confidence_score': self.confidence_score,
            'input_text': self.input_text,
            'recommendations': self.recommendations,
            'created_at': str(self.created_at)
        }

    @staticmethod
    def compute_risk(confidence_score):
        """Determine risk level from confidence score."""
        if confidence_score < 40:
            return 'Low Risk'
        elif confidence_score < 70:
            return 'Medium Risk'  
        else:
            return 'High Risk'

    def __repr__(self):
        return f'<Prediction id={self.id} emotion={self.final_emotion} risk={self.risk_level}>'

"""
Prediction model for Student Mental Health AI
"""
from datetime import datetime


class Prediction:
    """Stores emotion prediction results for a student."""

    RISK_LEVELS = ['Low Risk', 'Medium Risk', 'High Risk']

    EMOTIONS = [
        'Happy', 'Sad', 'Stress', 'Anxiety',
        'Angry', 'Neutral', 'Fear'
    ]

    EMOTION_DISTRESS = {
        'Happy': 0,
        'Neutral': 20,
        'Sad': 60,
        'Stress': 55,
        'Anxiety': 65,
        'Angry': 60,
        'Fear': 70
    }

    def __init__(
        self, id, student_id, prediction_type, final_emotion,
        risk_level, confidence_score, text_emotion=None,
        speech_emotion=None, behavior_emotion=None,
        input_text=None, recommendations=None, created_at=None
    ):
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
        """
        Legacy confidence-based classification.
        Retained for compatibility with existing project modules.
        This is NOT a mental-health risk assessment.
        """
        if confidence_score < 40:
            return 'Low Risk'
        elif confidence_score < 70:
            return 'Medium Risk'
        else:
            return 'High Risk'

    @staticmethod
    def compute_emotion_risk(emotions):
        """
        Estimate an emotion-based wellbeing concern level.
        This is an indicative screening signal, not a diagnosis.
        """

        if not emotions:
            return 'Not Assessed'

        distress_scores = []

        for emotion in emotions:
            if not emotion:
                continue

            normalized_emotion = str(emotion).strip().title()

            if normalized_emotion in Prediction.EMOTION_DISTRESS:
                distress_scores.append(
                    Prediction.EMOTION_DISTRESS[normalized_emotion]
                )

        if not distress_scores:
            return 'Not Assessed'

        average_distress = (
            sum(distress_scores) / len(distress_scores)
        )

        if average_distress < 35:
            return 'Low Risk'
        elif average_distress < 60:
            return 'Medium Risk'
        else:
            return 'High Risk'

    def __repr__(self):
        return (
            f'<Prediction id={self.id} '
            f'emotion={self.final_emotion} '
            f'risk={self.risk_level}>'
        )

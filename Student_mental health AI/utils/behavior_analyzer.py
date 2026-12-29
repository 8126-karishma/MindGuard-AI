"""
Behaviour Analyzer - rule-based scoring using student academic/lifestyle data.
"""
import random
from models.prediction import Prediction

BEHAVIOR_RECOMMENDATIONS = {
    'Happy': [
        "Excellent lifestyle balance! Keep maintaining good habits.",
        "Your attendance and sleep habits are commendable.",
        "Continue engaging in social activities for wellbeing."
    ],
    'Neutral': [
        "Your lifestyle is balanced but can be improved.",
        "Aim to increase attendance and sleep consistency.",
        "Set small daily goals for better academic performance."
    ],
    'Stress': [
        "Your academic load may be causing stress. Talk to an advisor.",
        "Consider reducing extracurricular burden temporarily.",
        "Practice relaxation techniques daily.",
        "Prioritize 7-8 hours of sleep each night."
    ],
    'Anxiety': [
        "Low social activity and poor sleep increase anxiety.",
        "Join a student group or club for social connection.",
        "Consult the campus counselor about anxiety management.",
        "Practice mindfulness and breathing exercises."
    ],
    'Sad': [
        "Low engagement and CGPA drop may indicate emotional distress.",
        "Speak with a mentor or counselor immediately.",
        "Reconnect with friends and social activities.",
        "Seek academic support if studies feel overwhelming."
    ],
    'Angry': [
        "High stress combined with low sleep can cause irritability.",
        "Exercise regularly to manage frustration.",
        "Seek conflict resolution support from the student office.",
        "Improve sleep schedule to regulate emotions."
    ]
}


class BehaviorAnalyzer:
    """Analyzes student behavioral and academic data to predict emotional state."""

    def analyze(self, attendance, cgpa, stress_level, sleep_hours, social_activity) -> dict:
        """
        Score student data and classify emotional state.

        Parameters:
            attendance     (float): 0–100 %
            cgpa           (float): 0–10
            stress_level   (int):   1–10
            sleep_hours    (float): hours per night
            social_activity(int):   1–10
        """
        score = 0  # Higher = more distress

        # Attendance impact
        if attendance < 50:
            score += 30
        elif attendance < 75:
            score += 15
        else:
            score -= 5

        # CGPA impact
        if cgpa < 4.0:
            score += 25
        elif cgpa < 6.0:
            score += 10
        elif cgpa >= 8.0:
            score -= 10

        # Stress level impact (1-10 scale)
        score += stress_level * 5

        # Sleep impact
        if sleep_hours < 5:
            score += 20
        elif sleep_hours < 6:
            score += 10
        elif sleep_hours > 9:
            score += 5

        # Social activity impact (1-10 scale; lower = more isolated)
        score += (10 - social_activity) * 3

        # Normalize to 0-100
        score = max(0, min(score, 100))

        # Map score to emotion and confidence
        if score >= 75:
            emotion = random.choice(['Sad', 'Anxiety'])
            confidence = round(min(score + random.uniform(0, 10), 99), 2)
        elif score >= 55:
            emotion = random.choice(['Stress', 'Angry'])
            confidence = round(score + random.uniform(-5, 5), 2)
        elif score >= 30:
            emotion = 'Neutral'
            confidence = round(score, 2)
        else:
            emotion = 'Happy'
            confidence = round(max(10, score), 2)

        risk_level = Prediction.compute_risk(confidence)
        recommendations = random.sample(
            BEHAVIOR_RECOMMENDATIONS.get(emotion, BEHAVIOR_RECOMMENDATIONS['Neutral']),
            min(3, len(BEHAVIOR_RECOMMENDATIONS.get(emotion, [])))
        )

        return {
            'emotion': emotion,
            'confidence': confidence,
            'risk_level': risk_level,
            'recommendations': recommendations,
            'behavior_score': score,
            'breakdown': {
                'attendance_impact': 'Low' if attendance >= 75 else ('Medium' if attendance >= 50 else 'High'),
                'cgpa_impact': 'Low' if cgpa >= 7 else ('Medium' if cgpa >= 5 else 'High'),
                'stress_impact': 'Low' if stress_level <= 3 else ('Medium' if stress_level <= 6 else 'High'),
                'sleep_impact': 'Low' if 6 <= sleep_hours <= 9 else 'High',
                'social_impact': 'Low' if social_activity >= 7 else ('Medium' if social_activity >= 4 else 'High')
            }
        }
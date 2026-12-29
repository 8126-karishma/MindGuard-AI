"""
MindGuard AI
Wellness Score Engine

Calculates an overall mental wellness score based on
behavioral indicators and AI emotion predictions.
"""

from dataclasses import dataclass
from typing import Dict, List


@dataclass
class WellnessResult:
    score: int
    status: str
    color: str
    progress: int
    strengths: List[str]
    concerns: List[str]
    suggestions: List[str]


class WellnessScore:

    @staticmethod
    def calculate(
        attendance: float = 100,
        sleep_hours: float = 8,
        stress_level: int = 1,
        social_activity: int = 10,
        emotion: str = "neutral",
        risk_level: str = "low"
    ) -> Dict:
        """
        Calculate Mental Wellness Score (0-100)
        """

        score = 100

        strengths = []
        concerns = []
        suggestions = []

        # ---------------------------------------------------
        # Attendance
        # ---------------------------------------------------

        if attendance >= 90:
            strengths.append("Excellent attendance")
        elif attendance >= 75:
            strengths.append("Good attendance")
            score -= 5
        elif attendance >= 60:
            concerns.append("Attendance is decreasing")
            score -= 12
            suggestions.append("Attend classes more regularly.")
        else:
            concerns.append("Very low attendance")
            score -= 20
            suggestions.append(
                "Meet your faculty mentor regarding attendance."
            )

        # ---------------------------------------------------
        # Sleep
        # ---------------------------------------------------

        if sleep_hours >= 7:
            strengths.append("Healthy sleeping habits")
        elif sleep_hours >= 6:
            score -= 5
            concerns.append("Sleep could be improved")
            suggestions.append("Aim for 7-8 hours of sleep.")
        elif sleep_hours >= 5:
            score -= 12
            concerns.append("Poor sleep schedule")
            suggestions.append("Reduce late-night activities.")
        else:
            score -= 20
            concerns.append("Very low sleep duration")
            suggestions.append("Prioritize proper sleep immediately.")

        # ---------------------------------------------------
        # Stress
        # ---------------------------------------------------

        if stress_level <= 3:
            strengths.append("Low stress level")
        elif stress_level <= 6:
            score -= 8
            concerns.append("Moderate stress")
            suggestions.append("Take short breaks while studying.")
        elif stress_level <= 8:
            score -= 18
            concerns.append("High stress level")
            suggestions.append("Practice meditation.")
        else:
            score -= 30
            concerns.append("Extremely high stress")
            suggestions.append(
                "Consult a counselor if stress continues."
            )

        # ---------------------------------------------------
        # Social Activity
        # ---------------------------------------------------

        if social_activity >= 7:
            strengths.append("Good social interaction")
        elif social_activity >= 5:
            score -= 5
        elif social_activity >= 3:
            score -= 10
            concerns.append("Limited social interaction")
            suggestions.append(
                "Spend time with friends and family."
            )
        else:
            score -= 18
            concerns.append("Very low social engagement")
            suggestions.append(
                "Participate in social activities."
            )

        # ---------------------------------------------------
        # Emotion
        # ---------------------------------------------------

        emotion = emotion.lower()

        emotion_penalty = {
            "happy": 0,
            "excited": 0,
            "neutral": 3,
            "calm": 2,
            "stress": 18,
            "stressed": 18,
            "anxiety": 22,
            "anxious": 22,
            "sad": 20,
            "angry": 18,
            "fear": 20,
            "depressed": 30
        }

        score -= emotion_penalty.get(emotion, 5)

        # ---------------------------------------------------
        # Risk
        # ---------------------------------------------------

        risk_level = risk_level.lower()

        if risk_level == "low":
            pass

        elif risk_level == "medium":
            score -= 8

        elif risk_level == "high":
            score -= 18

        # ---------------------------------------------------
        # Clamp score
        # ---------------------------------------------------

        score = max(0, min(100, score))

        # ---------------------------------------------------
        # Status
        # ---------------------------------------------------

        if score >= 90:
            status = "Excellent"
            color = "#28a745"

        elif score >= 75:
            status = "Good"
            color = "#20c997"

        elif score >= 60:
            status = "Moderate"
            color = "#ffc107"

        elif score >= 40:
            status = "Needs Attention"
            color = "#fd7e14"

        else:
            status = "High Risk"
            color = "#dc3545"

        # ---------------------------------------------------
        # Default suggestions
        # ---------------------------------------------------

        if not suggestions:
            suggestions.append(
                "Maintain your healthy lifestyle."
            )

        return {
            "score": score,
            "status": status,
            "color": color,
            "progress": score,
            "strengths": strengths,
            "concerns": concerns,
            "suggestions": suggestions
        }

    @staticmethod
    def score_to_message(score: int) -> str:

        if score >= 90:
            return (
                "Excellent mental wellness. "
                "Keep maintaining your healthy habits."
            )

        elif score >= 75:
            return (
                "Good mental wellness. "
                "Continue your positive routine."
            )

        elif score >= 60:
            return (
                "Moderate wellness. "
                "Some improvements are recommended."
            )

        elif score >= 40:
            return (
                "Your wellness needs attention. "
                "Consider improving sleep and stress management."
            )

        else:
            return (
                "High mental health risk detected. "
                "Please consult a counselor."
            )

    @staticmethod
    def progress_color(score: int) -> str:

        if score >= 90:
            return "success"

        elif score >= 75:
            return "info"

        elif score >= 60:
            return "warning"

        else:
            return "danger"
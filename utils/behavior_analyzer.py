"""
MindGuard - Behaviour Analysis Module

Uses student-provided academic and lifestyle information
to identify possible emotional wellbeing patterns.

This is an experimental rule-based system, not a
clinical mental-health assessment.
"""

from models.prediction import Prediction


BEHAVIOR_RECOMMENDATIONS = {
    "Happy": [
        "Continue maintaining healthy daily habits.",
        "Keep a balanced study and sleep routine.",
        "Stay connected with friends and family."
    ],

    "Neutral": [
        "Set small and achievable daily goals.",
        "Maintain consistent sleep and study routines.",
        "Monitor your wellbeing regularly."
    ],

    "Stress": [
        "Break large academic tasks into smaller steps.",
        "Take regular breaks during study sessions.",
        "Prioritize 7-9 hours of sleep.",
        "Speak with an academic advisor if workload feels overwhelming."
    ],

    "Anxiety": [
        "Try simple breathing and relaxation exercises.",
        "Connect with supportive friends or family.",
        "Consider speaking with a campus counselor."
    ],

    "Sad": [
        "Stay connected with people you trust.",
        "Consider talking to a mentor or counselor.",
        "Seek academic support if studies feel overwhelming."
    ],

    "Angry": [
        "Take a short break when feeling frustrated.",
        "Try regular physical activity.",
        "Practice relaxation and healthy communication."
    ]
}


class BehaviorAnalyzer:
    """Analyzes self-reported student academic and lifestyle data."""

    def analyze(
        self,
        attendance,
        cgpa,
        stress_level,
        sleep_hours,
        social_activity
    ) -> dict:

        # Convert and validate inputs
        try:
            attendance = float(attendance)
            cgpa = float(cgpa)
            stress_level = int(stress_level)
            sleep_hours = float(sleep_hours)
            social_activity = int(social_activity)

        except (TypeError, ValueError):
            raise ValueError("All behaviour inputs must be valid numbers.")

        if not 0 <= attendance <= 100:
            raise ValueError("Attendance must be between 0 and 100.")

        if not 0 <= cgpa <= 10:
            raise ValueError("CGPA must be between 0 and 10.")

        if not 1 <= stress_level <= 10:
            raise ValueError("Stress level must be between 1 and 10.")

        if not 0 <= sleep_hours <= 24:
            raise ValueError("Sleep hours must be between 0 and 24.")

        if not 1 <= social_activity <= 10:
            raise ValueError("Social activity must be between 1 and 10.")

        score = 0

        # Attendance contribution
        if attendance < 50:
            attendance_impact = "High"
            score += 25
        elif attendance < 75:
            attendance_impact = "Medium"
            score += 12
        else:
            attendance_impact = "Low"

        # CGPA contribution
        if cgpa < 4:
            cgpa_impact = "High"
            score += 20
        elif cgpa < 6:
            cgpa_impact = "Medium"
            score += 10
        else:
            cgpa_impact = "Low"

        # Self-reported stress
        if stress_level >= 8:
            stress_impact = "High"
        elif stress_level >= 5:
            stress_impact = "Medium"
        else:
            stress_impact = "Low"

        score += stress_level * 5

        # Sleep contribution
        if sleep_hours < 5:
            sleep_impact = "High"
            score += 20
        elif sleep_hours < 6:
            sleep_impact = "Medium"
            score += 10
        elif sleep_hours > 9:
            sleep_impact = "Medium"
            score += 5
        else:
            sleep_impact = "Low"

        # Social activity contribution
        if social_activity <= 3:
            social_impact = "High"
        elif social_activity <= 6:
            social_impact = "Medium"
        else:
            social_impact = "Low"

        score += (10 - social_activity) * 3

        # Keep score between 0 and 100
        score = max(0, min(100, score))

        # Determine emotional tendency
        if score >= 75:
            emotion = "Anxiety"
        elif score >= 60:
            emotion = "Sad"
        elif score >= 45:
            emotion = "Stress"
        elif score >= 30:
            emotion = "Neutral"
        else:
            emotion = "Happy"

        confidence = round(float(score), 2)

        # Preserve the project's existing risk classification
        risk_level = Prediction.compute_risk(confidence)

        recommendations = BEHAVIOR_RECOMMENDATIONS[emotion]

        return {
            "emotion": emotion,
            "emotion_tendency": emotion,
            "confidence": confidence,
            "risk_level": risk_level,
            "behavior_score": score,
            "recommendations": recommendations,

            "breakdown": {
                "attendance_impact": attendance_impact,
                "cgpa_impact": cgpa_impact,
                "stress_impact": stress_impact,
                "sleep_impact": sleep_impact,
                "social_impact": social_impact
            },

            "analysis_type": "Rule-Based Behaviour Analysis",
            "disclaimer": (
                "This result reflects self-reported academic and "
                "lifestyle information. It is not a medical diagnosis."
            )
        }


if __name__ == "__main__":

    analyzer = BehaviorAnalyzer()

    result = analyzer.analyze(
        attendance=75,
        cgpa=7.5,
        stress_level=5,
        sleep_hours=7,
        social_activity=6
    )

    print("\nMindGuard Behaviour Analysis")
    print("----------------------------")

    for key, value in result.items():
        print(f"{key}: {value}")
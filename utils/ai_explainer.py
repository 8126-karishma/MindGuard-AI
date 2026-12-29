"""
MindGuard AI
Explainable AI Engine (XAI)

Generates human-readable explanations for AI predictions.
"""

from typing import Dict, List


class AIExplainer:

    @staticmethod
    def explain(
        attendance: float = 100,
        sleep_hours: float = 8,
        stress_level: int = 1,
        social_activity: int = 10,
        text_emotion: str = None,
        speech_emotion: str = None,
        behavior_emotion: str = None,
        final_emotion: str = "neutral",
        confidence: float = 0.90,
        risk_level: str = "low"
    ) -> Dict:

        explanation = []

        strengths = []

        feature_importance = {}

        # ------------------------------------------
        # Attendance
        # ------------------------------------------

        if attendance >= 85:
            strengths.append(
                "Good attendance contributes positively."
            )
            feature_importance["Attendance"] = 5

        elif attendance >= 60:
            explanation.append(
                f"Attendance is moderate ({attendance}%)."
            )
            feature_importance["Attendance"] = 15

        else:
            explanation.append(
                f"Low attendance ({attendance}%) indicates possible academic stress."
            )
            feature_importance["Attendance"] = 25

        # ------------------------------------------
        # Sleep
        # ------------------------------------------

        if sleep_hours >= 7:
            strengths.append(
                "Healthy sleep schedule detected."
            )
            feature_importance["Sleep"] = 5

        elif sleep_hours >= 6:
            explanation.append(
                f"Sleep duration is slightly low ({sleep_hours} hrs)."
            )
            feature_importance["Sleep"] = 15

        elif sleep_hours >= 5:
            explanation.append(
                f"Poor sleep ({sleep_hours} hrs) strongly influenced the prediction."
            )
            feature_importance["Sleep"] = 25

        else:
            explanation.append(
                f"Very low sleep ({sleep_hours} hrs) is a major contributor."
            )
            feature_importance["Sleep"] = 35

        # ------------------------------------------
        # Stress
        # ------------------------------------------

        if stress_level <= 3:
            strengths.append(
                "Stress level is within a healthy range."
            )
            feature_importance["Stress"] = 5

        elif stress_level <= 6:
            explanation.append(
                f"Moderate stress level ({stress_level}/10)."
            )
            feature_importance["Stress"] = 15

        elif stress_level <= 8:
            explanation.append(
                f"High stress level ({stress_level}/10) affected the prediction."
            )
            feature_importance["Stress"] = 25

        else:
            explanation.append(
                f"Extremely high stress ({stress_level}/10) is the strongest factor."
            )
            feature_importance["Stress"] = 35

        # ------------------------------------------
        # Social Activity
        # ------------------------------------------

        if social_activity >= 7:
            strengths.append(
                "Healthy social interaction detected."
            )
            feature_importance["Social Activity"] = 5

        elif social_activity >= 5:
            explanation.append(
                "Average social interaction."
            )
            feature_importance["Social Activity"] = 10

        else:
            explanation.append(
                "Low social interaction may affect emotional wellbeing."
            )
            feature_importance["Social Activity"] = 20

        # ------------------------------------------
        # Text Emotion
        # ------------------------------------------

        if text_emotion:

            if text_emotion.lower() in [
                "stress",
                "sad",
                "anxiety",
                "angry",
                "depressed"
            ]:

                explanation.append(
                    f"Text analysis detected '{text_emotion.title()}'."
                )

                feature_importance["Text Analysis"] = 20

            else:

                strengths.append(
                    f"Positive text emotion detected ({text_emotion.title()})."
                )

        # ------------------------------------------
        # Speech Emotion
        # ------------------------------------------

        if speech_emotion:

            if speech_emotion.lower() in [
                "stress",
                "sad",
                "anxiety",
                "angry",
                "depressed"
            ]:

                explanation.append(
                    f"Speech analysis detected '{speech_emotion.title()}'."
                )

                feature_importance["Speech Analysis"] = 20

            else:

                strengths.append(
                    f"Speech emotion appears positive ({speech_emotion.title()})."
                )

        # ------------------------------------------
        # Behavior Emotion
        # ------------------------------------------

        if behavior_emotion:

            if behavior_emotion.lower() != "happy":

                explanation.append(
                    f"Behavior analysis indicates '{behavior_emotion.title()}'."
                )

                feature_importance["Behavior"] = 20

        # ------------------------------------------
        # Confidence Explanation
        # ------------------------------------------

        if confidence >= 0.90:

            confidence_msg = (
                "AI confidence is very high."
            )

        elif confidence >= 0.75:

            confidence_msg = (
                "AI confidence is high."
            )

        elif confidence >= 0.60:

            confidence_msg = (
                "AI confidence is moderate."
            )

        else:

            confidence_msg = (
                "Prediction confidence is relatively low."
            )

        # ------------------------------------------
        # Risk Explanation
        # ------------------------------------------

        risk_level = risk_level.lower()

        if risk_level == "high":

            risk_msg = (
                "Multiple negative indicators contributed to a HIGH RISK prediction."
            )

        elif risk_level == "medium":

            risk_msg = (
                "Several warning signs were detected."
            )

        else:

            risk_msg = (
                "No major mental health risks were detected."
            )

        # ------------------------------------------
        # Summary
        # ------------------------------------------

        summary = (
            f"The AI predicted '{final_emotion.title()}' "
            f"based on behavioral indicators, "
            f"speech patterns, textual emotions, "
            f"and wellness metrics."
        )

        # ------------------------------------------
        # Return
        # ------------------------------------------

        return {

            "summary": summary,

            "final_emotion": final_emotion,

            "confidence": confidence,

            "confidence_message": confidence_msg,

            "risk_message": risk_msg,

            "strengths": strengths,

            "explanation": explanation,

            "feature_importance": feature_importance
        }
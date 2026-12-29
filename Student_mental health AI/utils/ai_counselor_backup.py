"""
MindGuard 3.0 - AI Chat Counselor

Rule-based supportive counselor that uses the student's
current emotional and wellness information.
"""

import re


class AICounselor:
    """Provides supportive responses based on student context."""

    HIGH_RISK_KEYWORDS = [
        "suicide",
        "kill myself",
        "end my life",
        "want to die",
        "don't want to live",
        "do not want to live",
        "self harm",
        "self-harm",
        "hurt myself",
        "harm myself",
    ]

    ANXIETY_KEYWORDS = [
        "anxious",
        "anxiety",
        "worried",
        "worry",
        "panic",
        "nervous",
        "fear",
        "overthinking",
    ]

    STRESS_KEYWORDS = [
        "stress",
        "stressed",
        "pressure",
        "exam",
        "exams",
        "study",
        "studies",
        "assignment",
        "college",
    ]

    SAD_KEYWORDS = [
        "sad",
        "lonely",
        "alone",
        "depressed",
        "cry",
        "crying",
        "hopeless",
        "unhappy",
    ]

    SLEEP_KEYWORDS = [
        "sleep",
        "sleeping",
        "insomnia",
        "tired",
        "sleepy",
        "can't sleep",
    ]

    @classmethod
    def _contains_keyword(cls, message, keywords):
        """Check whether a message contains any keyword."""

        message = message.lower()

        return any(
            keyword in message
            for keyword in keywords
        )

    @classmethod
    def _high_risk_response(cls):
        """Return a safety-focused response."""

        return (
            "I'm really sorry that you're going through this. "
            "You don't have to handle this alone. "
            "Please reach out to someone you trust, such as a "
            "family member, close friend, teacher, counselor, or "
            "mental-health professional, and stay with someone if "
            "you feel you may hurt yourself. "
            "If you are in immediate danger, contact your local "
            "emergency service or go to the nearest emergency "
            "department."
        )

    @classmethod
    def generate_response(
        cls,
        message,
        emotion="Neutral",
        risk_level="low",
        wellness_score=None,
        attendance=None,
        sleep_hours=None,
        stress_level=None,
        social_activity=None,
    ):
        """
        Generate a supportive response.

        Parameters are optional so the counselor can still work
        when some student information is unavailable.
        """

        if not message:
            return (
                "I'm here to listen. "
                "Tell me what has been bothering you recently."
            )

        message = str(message).strip()

        if not message:
            return (
                "I'm here to listen. "
                "Tell me what has been bothering you recently."
            )

        # ---------------------------------------------------------
        # High-risk safety check
        # ---------------------------------------------------------

        if cls._contains_keyword(
            message,
            cls.HIGH_RISK_KEYWORDS
        ):
            return cls._high_risk_response()

        risk_text = str(risk_level or "").lower()

        if "high" in risk_text:
            high_risk_context = True
        else:
            high_risk_context = False

        # ---------------------------------------------------------
        # Anxiety
        # ---------------------------------------------------------

        if cls._contains_keyword(
            message,
            cls.ANXIETY_KEYWORDS
        ):
            response = (
                "It sounds like you're dealing with a lot of worry "
                "right now. Try taking a slow breath and focus on "
                "one thing you can control at this moment. "
                "Breaking a large problem into smaller tasks can "
                "also make it feel more manageable."
            )

            if sleep_hours is not None and sleep_hours < 6:
                response += (
                    " Your sleep appears to be on the lower side, "
                    "so giving yourself enough time to rest may also help."
                )

            return response

        # ---------------------------------------------------------
        # Stress / Exams
        # ---------------------------------------------------------

        if cls._contains_keyword(
            message,
            cls.STRESS_KEYWORDS
        ):
            response = (
                "Academic pressure can feel overwhelming, especially "
                "during exams. Try making a short study plan with "
                "small achievable tasks instead of thinking about "
                "everything at once. Take regular short breaks and "
                "give yourself enough time to rest."
            )

            if stress_level is not None and stress_level >= 7:
                response += (
                    " Since your reported stress level is quite high, "
                    "consider talking with a teacher, mentor, counselor, "
                    "or someone you trust."
                )

            return response

        # ---------------------------------------------------------
        # Sadness / Loneliness
        # ---------------------------------------------------------

        if cls._contains_keyword(
            message,
            cls.SAD_KEYWORDS
        ):
            response = (
                "I'm sorry you're feeling this way. Talking to someone "
                "you trust can make difficult feelings easier to handle. "
                "Try not to isolate yourself completely, and consider "
                "doing one small activity that normally gives you comfort."
            )

            if social_activity is not None and social_activity < 4:
                response += (
                    " Increasing positive social interaction gradually "
                    "may also help you feel more connected."
                )

            return response

        # ---------------------------------------------------------
        # Sleep
        # ---------------------------------------------------------

        if cls._contains_keyword(
            message,
            cls.SLEEP_KEYWORDS
        ):
            return (
                "Good sleep is important for concentration, mood, and "
                "academic performance. Try keeping a consistent sleep "
                "schedule, reducing screen use before bed, and avoiding "
                "heavy study sessions immediately before sleeping."
            )

        # ---------------------------------------------------------
        # High-risk context from assessment
        # ---------------------------------------------------------

        if high_risk_context:
            return (
                "Your recent assessment indicates a higher level of "
                "concern. Please take your wellbeing seriously and "
                "consider speaking with a counselor, teacher, mentor, "
                "or another trusted person. If you feel unsafe or think "
                "you may hurt yourself, seek immediate help from local "
                "emergency services or a nearby emergency department."
            )

        # ---------------------------------------------------------
        # Emotion-based response
        # ---------------------------------------------------------

        emotion_text = str(emotion or "").lower()

        if emotion_text == "happy":
            return (
                "It's good to hear that you're doing well. "
                "Keep maintaining the habits that support your wellbeing, "
                "including healthy sleep, regular activity, and positive "
                "social connections."
            )

        if emotion_text in ("stress", "angry"):
            return (
                "It looks like you may be experiencing some stress. "
                "Try taking a short break, breathing slowly, and "
                "returning to your work one task at a time. "
                "Talking with someone you trust can also help."
            )

        if emotion_text in ("sad", "anxiety"):
            return (
                "It sounds like you may be going through a difficult "
                "period. Be kind to yourself and consider talking with "
                "someone you trust. Small routines, rest, and positive "
                "social interaction can help."
            )

        # ---------------------------------------------------------
        # Wellness score
        # ---------------------------------------------------------

        if wellness_score is not None:

            try:
                score = float(wellness_score)

                if score >= 80:
                    return (
                        "Your wellness indicators look encouraging. "
                        "Keep maintaining your current healthy routines "
                        "and continue paying attention to your sleep, "
                        "stress, and study-life balance."
                    )

                if score >= 60:
                    return (
                        "Your overall wellbeing appears fairly balanced, "
                        "but there may be some areas you can improve. "
                        "Focus on consistent sleep, manageable study goals, "
                        "and regular breaks."
                    )

                return (
                    "Some of your current wellbeing indicators suggest "
                    "that you may need more support and self-care. "
                    "Try improving one area at a time and consider "
                    "speaking with a trusted person or counselor."
                )

            except (TypeError, ValueError):
                pass

        # ---------------------------------------------------------
        # Default response
        # ---------------------------------------------------------

        return (
            "Thank you for sharing that with me. "
            "I'm here to listen and help you think through what you're "
            "experiencing. What is the main thing that is worrying you "
            "right now?"
        )
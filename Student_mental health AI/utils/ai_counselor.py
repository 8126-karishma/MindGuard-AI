
"""
MindGuard - AI Chat Counselor
Gemini integration with local rule-based fallback.

Only the current message and up to five previous exchanges
are sent to Gemini, and only when the student gives consent.
"""

import os
import logging
import re

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

logger = logging.getLogger(__name__)


class AICounselor:
    """Provides supportive responses for MindGuard students."""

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
        "anxious", "anxiety", "worried", "worry",
        "panic", "nervous", "fear", "overthinking"
    ]

    STRESS_KEYWORDS = [
        "stress", "stressed", "pressure", "exam",
        "exams", "study", "studies", "assignment", "college"
    ]

    SAD_KEYWORDS = [
        "sad", "lonely", "alone", "depressed",
        "cry", "crying", "hopeless", "unhappy"
    ]

    SLEEP_KEYWORDS = [
        "sleep", "sleeping", "insomnia",
        "tired", "sleepy", "can't sleep"
    ]

    @classmethod
    def _contains_keyword(cls, message, keywords):
        message = str(message or "").lower()
        return any(keyword in message for keyword in keywords)

    @classmethod
    def _high_risk_response(cls):
        return (
            "I'm really sorry that you're going through this. "
            "You don't have to handle this alone. Please reach out "
            "to someone you trust, such as a family member, close "
            "friend, teacher, counselor, or mental-health professional. "
            "If you feel you may hurt yourself, try to stay with "
            "someone who can support you. If you are in immediate "
            "danger, contact your local emergency service or go to "
            "the nearest emergency department."
        )

    @classmethod
    def _generate_rule_based_response(
        cls,
        message,
        emotion="Neutral",
        risk_level="low",
        wellness_score=None,
        attendance=None,
        sleep_hours=None,
        stress_level=None,
        social_activity=None
    ):
        """Existing local counselor. Does not call Google."""

        if not message or not str(message).strip():
            return "I'm here to listen. Tell me what has been bothering you recently."

        message = str(message).strip()

        if cls._contains_keyword(message, cls.HIGH_RISK_KEYWORDS):
            return cls._high_risk_response()

        risk_text = str(risk_level or "").lower()
        high_risk_context = "high" in risk_text

        if cls._contains_keyword(message, cls.ANXIETY_KEYWORDS):
            response = (
                "It sounds like you're dealing with a lot of worry right now. "
                "Try taking a slow breath and focus on one thing you can "
                "control at this moment. Breaking a large problem into "
                "smaller tasks can also make it feel more manageable."
            )

            if sleep_hours is not None and sleep_hours < 6:
                response += (
                    " Getting enough rest may also help you feel better."
                )

            return response

        if cls._contains_keyword(message, cls.STRESS_KEYWORDS):
            response = (
                "Academic pressure can feel overwhelming, especially during "
                "exams. Try making a short study plan with small achievable "
                "tasks instead of thinking about everything at once. Take "
                "regular short breaks and give yourself enough time to rest."
            )

            if stress_level is not None and stress_level >= 7:
                response += (
                    " Consider talking with a teacher, mentor, counselor, "
                    "or someone you trust."
                )

            return response

        if cls._contains_keyword(message, cls.SAD_KEYWORDS):
            response = (
                "I'm sorry you're feeling this way. Talking to someone "
                "you trust can make difficult feelings easier to handle. "
                "Try not to isolate yourself completely, and consider doing "
                "one small activity that normally gives you comfort."
            )

            if social_activity is not None and social_activity < 4:
                response += (
                    " Gradually increasing positive social interaction "
                    "may help you feel more connected."
                )

            return response

        if cls._contains_keyword(message, cls.SLEEP_KEYWORDS):
            return (
                "Good sleep is important for concentration, mood, and "
                "academic performance. Try keeping a consistent sleep "
                "schedule, reducing screen use before bed, and avoiding "
                "heavy study sessions immediately before sleeping."
            )

        if high_risk_context:
            return cls._high_risk_response()

        emotion_text = str(emotion or "").lower()

        if emotion_text == "happy":
            return (
                "It's good to hear that you're doing well. Keep maintaining "
                "the habits that support your wellbeing, including healthy "
                "sleep, regular activity, and positive social connections."
            )

        if emotion_text in ("stress", "angry"):
            return (
                "It looks like you may be experiencing some stress. Try "
                "taking a short break, breathing slowly, and returning to "
                "your work one task at a time. Talking with someone you "
                "trust can also help."
            )

        if emotion_text in ("sad", "anxiety"):
            return (
                "It sounds like you may be going through a difficult period. "
                "Be kind to yourself and consider talking with someone you "
                "trust. Small routines, rest, and positive social interaction "
                "can help."
            )

        if wellness_score is not None:
            try:
                score = float(wellness_score)

                if score >= 80:
                    return (
                        "Your wellness indicators look encouraging. Keep "
                        "maintaining your healthy routines and paying "
                        "attention to your sleep, stress, and study-life balance."
                    )

                if score >= 60:
                    return (
                        "Your overall wellbeing appears fairly balanced, "
                        "but there may be areas you can improve. Focus on "
                        "consistent sleep, manageable study goals, and breaks."
                    )

                return (
                    "Some of your current wellbeing indicators suggest "
                    "that you may need more support and self-care. Try "
                    "improving one area at a time and consider speaking "
                    "with a trusted person or counselor."
                )

            except (TypeError, ValueError):
                pass

        return (
            "Thank you for sharing that with me. I'm here to listen and "
            "help you think through what you're experiencing. What is "
            "the main thing that is worrying you right now?"
        )

    @classmethod
    def _generate_gemini_response(cls, message, conversation_history=None):
        """Send only conversation text to Gemini."""

        api_key = os.getenv("GEMINI_API_KEY")
        model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured.")

        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=60000)
        )

        prompt = [
            """
You are MindGuard, a supportive student wellbeing conversation assistant.

Guidelines:
- Be empathetic, respectful, non-judgmental and encouraging.
- Use simple, clear language.
- Give practical and realistic suggestions.
- Keep responses concise and conversational.
- Ask a gentle follow-up question when useful.
- Do not diagnose mental health conditions.
- Do not claim to be a doctor or therapist.
- Do not replace professional mental health care.
- Never shame, blame, or judge the student.
- For possible immediate danger or self-harm, encourage the student
  to contact a trusted person and local emergency services.
- Do not claim that you have accessed student records or assessments.
            """.strip()
        ]

        # Only the five most recent previous exchanges.
        history = (conversation_history or [])[-5:]

        for item in history:
            if not isinstance(item, dict):
                continue

            previous_user = str(
                item.get("user_message") or ""
            ).strip()

            previous_ai = str(
                item.get("ai_response") or ""
            ).strip()

            if previous_user:
                prompt.append("Student: " + previous_user)

            if previous_ai:
                prompt.append("MindGuard: " + previous_ai)

        prompt.append("Student: " + message)
        prompt.append("MindGuard:")

        result = client.models.generate_content(
            model=model,
            contents="\n\n".join(prompt)
        )

        answer = getattr(result, "text", None)

        if not answer or not answer.strip():
            raise RuntimeError("Gemini returned an empty response.")

        return answer.strip()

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
        conversation_history=None,
        gemini_consent=False
    ):
        """
        Generate a response using Gemini only with consent.
        Otherwise use the local rule-based counselor.
        """

        message = str(message or "").strip()

        if not message:
            return "I'm here to listen. Tell me what has been bothering you recently."

        # Safety check happens locally before any Google request.
        if cls._contains_keyword(message, cls.HIGH_RISK_KEYWORDS):
            return cls._high_risk_response()

        # Do not send messages to Gemini if the assessment is high risk.
        if "high" in str(risk_level or "").lower():
            return cls._high_risk_response()

        # Consent is required for third-party processing.
        if not gemini_consent:
            return cls._generate_rule_based_response(
                message=message,
                emotion=emotion,
                risk_level=risk_level,
                wellness_score=wellness_score,
                attendance=attendance,
                sleep_hours=sleep_hours,
                stress_level=stress_level,
                social_activity=social_activity
            )

        try:
            return cls._generate_gemini_response(
                message=message,
                conversation_history=conversation_history
            )

        except Exception as error:
            logger.exception("[GEMINI] Response generation failed: %s", error)

            # Fall back to local counselor if Gemini is unavailable.
            return cls._generate_rule_based_response(
                message=message,
                emotion=emotion,
                risk_level=risk_level,
                wellness_score=wellness_score,
                attendance=attendance,
                sleep_hours=sleep_hours,
                stress_level=stress_level,
                social_activity=social_activity
            )


"""
MindGuard 3.0 - AI Chat Counselor

Features:
- Emotion-aware supportive responses
- Local keyword-based emotion recognition
- Family and parent conflict support
- Google Gemini integration with explicit consent
- Previous five chat exchanges when consent is granted
- Local high-risk safety handling
- Local fallback if Gemini is unavailable
"""

import os
import re

from dotenv import load_dotenv
from google import genai

load_dotenv()


class AICounselor:

    # --------------------------------------------------
    # SAFETY KEYWORDS
    # --------------------------------------------------

    HIGH_RISK_KEYWORDS = [
        "suicide",
        "suicidal",
        "kill myself",
        "end my life",
        "want to die",
        "thinking about dying",
        "hurt myself",
        "hurting myself",
        "harm myself",
        "self harm",
        "self-harm",
        "don't want to live",
        "do not want to live",
        "wish i was dead",
        "hopeless"
    ]

    # --------------------------------------------------
    # EMOTION KEYWORDS
    # --------------------------------------------------

    HAPPY_KEYWORDS = [
        "happy",
        "happiness",
        "joy",
        "joyful",
        "excited",
        "glad",
        "cheerful",
        "delighted",
        "good mood",
        "feeling positive",
        "feeling great",
        "feeling wonderful"
    ]

    ANXIETY_KEYWORDS = [
        "anxious",
        "anxiety",
        "worried",
        "worry",
        "panic",
        "nervous",
        "fear",
        "overthinking"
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
        "college"
    ]

    SAD_KEYWORDS = [
        "sad",
        "lonely",
        "alone",
        "depressed",
        "cry",
        "crying",
        "unhappy"
    ]

    SLEEP_KEYWORDS = [
        "sleep",
        "sleeping",
        "insomnia",
        "tired",
        "sleepy",
        "can't sleep"
    ]

    ANGRY_KEYWORDS = [
        "angry",
        "anger",
        "furious",
        "irritated",
        "frustrated"
    ]

    # --------------------------------------------------
    # FAMILY AND PARENT CONFLICT KEYWORDS
    # --------------------------------------------------

    FAMILY_KEYWORDS = [
        "mother",
        "mom",
        "mum",
        "father",
        "dad",
        "parent",
        "parents",
        "family",
        "guardian"
    ]

    FAMILY_CONFLICT_KEYWORDS = [
        "angry",
        "anger",
        "shouting",
        "shouted",
        "scolding",
        "scolded",
        "upset",
        "disappointed",
        "fighting",
        "fight",
        "arguing",
        "argument",
        "not talking to me",
        "blamed",
        "punished"
    ]

    # --------------------------------------------------
    # KEYWORD MATCHING
    # --------------------------------------------------

    @classmethod
    def _contains_keyword(cls, message, keywords):

        message = str(message or "").lower()

        for keyword in keywords:
            pattern = (
                r"(?<!\w)"
                + re.escape(keyword.lower()).replace(r"\ ", r"\s+")
                + r"(?!\w)"
            )

            if re.search(pattern, message):
                return True

        return False

    # --------------------------------------------------
    # HIGH-RISK RESPONSE
    # --------------------------------------------------

    @classmethod
    def _high_risk_response(cls):

        return (
            "I am glad you reached out. Your safety is important. "
            "If you feel you may hurt yourself, please do not stay alone. "
            "Contact someone you trust, such as a family member, friend, "
            "teacher, or counselor. "
            "For immediate emergencies in India, call 112. "
            "You can also contact Tele-MANAS at 14416 for mental-health "
            "support. Please seek help from a qualified mental-health "
            "professional."
        )

    # --------------------------------------------------
    # EMOTION NORMALIZATION
    # --------------------------------------------------

    @classmethod
    def _normalize_emotion(cls, emotion):

        value = str(emotion or "Neutral").strip().lower()

        aliases = {
            "happy": "Happy",
            "happiness": "Happy",
            "joy": "Happy",
            "joyful": "Happy",
            "excited": "Happy",
            "positive": "Happy",
            "positive emotion": "Happy",

            "sad": "Sad",
            "sadness": "Sad",
            "depressed": "Sad",

            "anxiety": "Anxiety",
            "anxious": "Anxiety",
            "fear": "Anxiety",

            "stress": "Stress",
            "stressed": "Stress",

            "angry": "Angry",
            "anger": "Angry",
            "frustrated": "Angry",

            "neutral": "Neutral"
        }

        if value in aliases:
            return aliases[value]

        if any(word in value for word in ["happy", "happiness", "joy"]):
            return "Happy"

        if "sad" in value or "depress" in value:
            return "Sad"

        if "anx" in value or "fear" in value:
            return "Anxiety"

        if "stress" in value:
            return "Stress"

        if "ang" in value or "frustrat" in value:
            return "Angry"

        return "Neutral"

    # --------------------------------------------------
    # LOCAL COUNSELOR RESPONSE
    # --------------------------------------------------

    @classmethod
    def _local_response(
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

        message = str(message or "").strip()
        lower_message = message.lower()

        # 1. Always prioritize safety.
        if cls._contains_keyword(
            message,
            cls.HIGH_RISK_KEYWORDS
        ):
            return cls._high_risk_response()

        # 2. Family and parent conflict response.
        # This must come before general stress and anger checks.
        if (
            cls._contains_keyword(
                message,
                cls.FAMILY_KEYWORDS
            )
            and cls._contains_keyword(
                message,
                cls.FAMILY_CONFLICT_KEYWORDS
            )
        ):
            return (
                "I understand that it can be upsetting when someone "
                "in your family is angry with you, especially when "
                "you are already dealing with academic pressure. ❤️\n\n"

                "Here are a few things you can try:\n\n"

                "1. **Take a short pause:** Give yourself some time "
                "to calm down before discussing the situation.\n\n"

                "2. **Talk calmly:** When things are more peaceful, "
                "explain how you feel without blaming anyone.\n\n"

                "3. **Explain your study situation:** Tell your "
                "parents what you are finding difficult and what "
                "you plan to improve.\n\n"

                "4. **Make a realistic timetable:** Start with "
                "small study sessions instead of putting too much "
                "pressure on yourself.\n\n"

                "If talking directly feels unsafe or too difficult, "
                "consider asking a trusted relative, teacher, or "
                "counselor for support.\n\n"

                "Would you like help making a simple study timetable "
                "or planning how to talk to your parents?"
            )

        # 3. Detect negative expressions before positive keywords.
        negative_happy = bool(
            re.search(
                r"\b(not happy|don't feel happy|do not feel happy|"
                r"never happy|unhappy|not feeling good)\b",
                lower_message
            )
        )

        # 4. Explicit positive emotion detection.
        if (
            not negative_happy
            and cls._contains_keyword(
                message,
                cls.HAPPY_KEYWORDS
            )
        ):
            return (
                "That's wonderful! 😊 I am really glad to hear "
                "that you are feeling happy today. "
                "What made your day special? "
                "Keep enjoying the positive moments and activities "
                "that make you feel good. "
                "Remember to celebrate your small achievements too!"
            )

        # 5. Anxiety response.
        if cls._contains_keyword(
            message,
            cls.ANXIETY_KEYWORDS
        ):
            return (
                "It sounds like you are dealing with a lot of worry. "
                "Try taking a slow breath and focus on one thing you "
                "can control. Breaking a large problem into smaller "
                "tasks can make it feel more manageable."
            )

        # 6. Stress response.
        if cls._contains_keyword(
            message,
            cls.STRESS_KEYWORDS
        ):
            return (
                "Academic pressure can feel overwhelming, especially "
                "during exams. Try making a short study plan with small "
                "achievable tasks. Take regular breaks and give yourself "
                "enough time to rest."
            )

        # 7. Sadness response.
        if cls._contains_keyword(
            message,
            cls.SAD_KEYWORDS
        ):
            return (
                "I am sorry you are feeling this way. Talking to someone "
                "you trust can help. Try doing one small activity that "
                "normally gives you comfort. You do not have to handle "
                "everything alone."
            )

        # 8. Sleep response.
        if cls._contains_keyword(
            message,
            cls.SLEEP_KEYWORDS
        ):
            return (
                "Good sleep is important for concentration and mood. "
                "Try keeping a consistent sleep schedule and reducing "
                "screen use before bedtime."
            )

        # 9. Anger response.
        if cls._contains_keyword(
            message,
            cls.ANGRY_KEYWORDS
        ):
            return (
                "It sounds like you may be feeling frustrated. "
                "Take a short pause before responding to the situation. "
                "Slow breathing or talking to someone you trust may help."
            )

        # 10. Use emotion model result when message keywords are insufficient.
        normalized_emotion = cls._normalize_emotion(emotion)

        emotion_responses = {

            "Happy": (
                "That's wonderful! 😊 It is great to hear that "
                "you may be feeling positive today. "
                "What is something that made you smile? "
                "Keep making time for the activities you enjoy."
            ),

            "Sad": (
                "It sounds like you may be going through a difficult "
                "time. Be kind to yourself. Consider talking with "
                "someone you trust and taking one small positive step."
            ),

            "Anxiety": (
                "You may be experiencing some worry or nervousness. "
                "Try slow breathing and focus on one manageable task "
                "at a time."
            ),

            "Stress": (
                "You may be experiencing stress. Divide your work into "
                "smaller tasks, take short breaks and give yourself "
                "enough time to rest."
            ),

            "Angry": (
                "It sounds like you may be feeling frustrated. "
                "Take a short pause before responding to the situation. "
                "Slow breathing or talking to someone you trust may help."
            )
        }

        if normalized_emotion in emotion_responses:
            return emotion_responses[normalized_emotion]

        # 11. Assessment-based support.
        if "high" in str(risk_level or "").lower():
            return (
                "Your recent assessment indicates a higher level of "
                "concern. Please consider speaking with a trusted "
                "person or qualified counselor."
            )

        # 12. General response.
        return (
            "Thank you for sharing that with me. I am here to listen. "
            "Can you tell me a little more about how you are feeling today?"
        )

    # --------------------------------------------------
    # FORMAT PREVIOUS CHAT HISTORY
    # --------------------------------------------------

    @staticmethod
    def _format_history(history):

        messages = []

        for chat in (history or [])[-5:]:

            if not isinstance(chat, dict):
                continue

            user_message = str(
                chat.get("user_message") or ""
            ).strip()

            ai_response = str(
                chat.get("ai_response") or ""
            ).strip()

            if user_message:
                messages.append(
                    "Student: " + user_message[:2000]
                )

            if ai_response:
                messages.append(
                    "Counselor: " + ai_response[:3000]
                )

        return "\n".join(messages)

    # --------------------------------------------------
    # GEMINI RESPONSE
    # --------------------------------------------------

    @classmethod
    def _generate_gemini_response(
        cls,
        message,
        conversation_history=None,
        emotion="Neutral",
        emotion_confidence=None
    ):

        api_key = os.getenv(
            "GEMINI_API_KEY",
            ""
        ).strip()

        model = os.getenv(
            "GEMINI_MODEL",
            "gemini-3.5-flash-lite"
        )

        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is missing."
            )

        client = genai.Client(
            api_key=api_key
        )

        history = cls._format_history(
            conversation_history
        )

        confidence_text = (
            f"{emotion_confidence}%"
            if emotion_confidence is not None
            else "Not available"
        )

        # Improved prompt for more relevant and readable answers.
        prompt = f"""
You are MindGuard, a supportive AI student wellbeing counselor.

YOUR ROLE:
Help students with academic pressure, emotions, family problems,
concentration, sleep, motivation and everyday challenges.

RESPONSE GUIDELINES:
- Respond with empathy, patience and kindness.
- Understand the student's actual problem before giving advice.
- Give practical suggestions relevant to the student's message.
- Use simple, natural English that students can understand.
- Avoid generic or repetitive answers.
- Do not judge, blame, shame or criticize the student.
- Never diagnose medical or physical health conditions.
- Never claim to replace a qualified professional.
- Do not invent personal information about the student.
- Do not treat emotion predictions as confirmed facts.
- Never minimize serious emotional distress.
- Encourage appropriate professional support when necessary.
- Ask one relevant follow-up question when appropriate.

FAMILY AND ACADEMIC PROBLEMS:
- Take family disagreements seriously.
- Do not automatically blame parents or students.
- Suggest calm communication when it is safe.
- Recommend support from a trusted adult when needed.
- Give realistic study and time-management suggestions.

FORMATTING:
- Use valid Markdown when it improves readability.
- Use **bold text** for important points.
- Use normal bullet points or numbered lists.
- Use short paragraphs and clear headings when useful.
- Never escape Markdown symbols.
- Never display literal formatting instructions such as \\*\\*.
- Do not put the entire response inside a code block.
- Avoid unnecessary headings and excessive emojis.

SAFETY:
- Never encourage self-harm or dangerous behavior.
- For immediate emergencies in India, mention 112.
- For mental health support in India, mention Tele-MANAS at 14416.
- Only mention crisis resources when relevant.
- Encourage the student to contact a trusted person or qualified
  professional when they may be in danger.

LOCALLY DETECTED EMOTION:
{emotion}

EMOTION MODEL CONFIDENCE:
{confidence_text}

PREVIOUS CONVERSATION:
{history}

CURRENT STUDENT MESSAGE:
{message}

Write a relevant, supportive and practical response.
"""

        result = client.models.generate_content(
            model=model,
            contents=prompt
        )

        answer = getattr(
            result,
            "text",
            None
        )

        if not answer or not answer.strip():
            raise RuntimeError(
                "Gemini returned an empty response."
            )

        return answer.strip()

    # --------------------------------------------------
    # MAIN RESPONSE FUNCTION
    # --------------------------------------------------

    @classmethod
    def generate_response(
        cls,
        message,
        emotion="Neutral",
        emotion_confidence=None,
        risk_level="low",
        wellness_score=None,
        attendance=None,
        sleep_hours=None,
        stress_level=None,
        social_activity=None,
        conversation_history=None,
        gemini_consent=False
    ):

        message = str(message or "").strip()

        if not message:
            return "Please tell me what is bothering you."

        emotion = cls._normalize_emotion(
            emotion
        )

        # 1. High-risk message check always comes first.
        if cls._contains_keyword(
            message,
            cls.HIGH_RISK_KEYWORDS
        ):
            print(
                "[LOCAL] High-risk message detected. Gemini skipped."
            )

            return cls._high_risk_response()

        # 2. High-risk assessment bypasses Gemini.
        if "high" in str(risk_level or "").lower():

            print(
                "[LOCAL] High-risk assessment. Gemini skipped."
            )

            return cls._local_response(
                message,
                emotion,
                risk_level,
                wellness_score,
                attendance,
                sleep_hours,
                stress_level,
                social_activity
            )

        # 3. Without explicit consent, use local counselor.
        if not gemini_consent:

            print(
                "[LOCAL] Consent not granted. Using local counselor."
            )

            return cls._local_response(
                message,
                emotion,
                risk_level,
                wellness_score,
                attendance,
                sleep_hours,
                stress_level,
                social_activity
            )

        # 4. Use Gemini only after consent and safety checks.
        print(
            "[GEMINI] Sending consented conversation to Gemini..."
        )

        try:

            answer = cls._generate_gemini_response(
                message=message,
                conversation_history=conversation_history,
                emotion=emotion,
                emotion_confidence=emotion_confidence
            )

            print(
                "[GEMINI] Response generated successfully."
            )

            return answer

        except Exception as error:

            print(
                f"[GEMINI] API failed ({type(error).__name__}). "
                "Using local fallback."
            )

            return cls._local_response(
                message,
                emotion,
                risk_level,
                wellness_score,
                attendance,
                sleep_hours,
                stress_level,
                social_activity
            )

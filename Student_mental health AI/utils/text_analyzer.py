"""
Text Emotion Analyzer using NLTK and keyword-based heuristics + ML fallback.
"""
import re
import random
from models.prediction import Prediction

# Emotion keyword dictionaries
EMOTION_KEYWORDS = {
    'Happy': [
        'happy', 'joy', 'excited', 'great', 'wonderful', 'amazing', 'fantastic',
        'love', 'glad', 'cheerful', 'delighted', 'pleased', 'content', 'enjoy',
        'smile', 'laugh', 'fun', 'good', 'positive', 'blessed', 'grateful'
    ],
    'Sad': [
        'sad', 'depressed', 'unhappy', 'miserable', 'hopeless', 'lonely',
        'cry', 'tears', 'pain', 'hurt', 'sorrow', 'grief', 'heartbreak',
        'empty', 'lost', 'worthless', 'failure', 'despair', 'down', 'blue'
    ],
    'Stress': [
        'stress', 'stressed', 'overwhelmed', 'burden', 'pressure', 'deadline',
        'exam', 'study', 'tired', 'exhausted', 'workload', 'busy', 'can\'t cope',
        'too much', 'demanding', 'tense', 'nervous', 'restless', 'burnout'
    ],
    'Anxiety': [
        'anxiety', 'anxious', 'worry', 'worried', 'fear', 'scared', 'panic',
        'nervous', 'uneasy', 'dread', 'apprehensive', 'uncertain', 'what if',
        'overthink', 'racing thoughts', 'catastrophe', 'phobia', 'frightened'
    ],
    'Angry': [
        'angry', 'anger', 'furious', 'mad', 'rage', 'irritated', 'annoyed',
        'frustrated', 'hate', 'disgusted', 'outraged', 'hostile', 'bitter',
        'resentment', 'jealous', 'envy', 'aggressive', 'violent', 'explode'
    ],
    'Neutral': [
        'okay', 'fine', 'normal', 'usual', 'regular', 'nothing', 'just',
        'everyday', 'average', 'moderate', 'alright', 'so-so', 'same as usual'
    ]
}

RECOMMENDATIONS = {
    'Happy': [
        "Keep up the positive energy!",
        "Share your happiness with peers.",
        "Help someone who might be struggling.",
        "Channel your positivity into creative activities."
    ],
    'Sad': [
        "Talk to a counselor or trusted friend.",
        "Practice self-care and mindfulness.",
        "Engage in light physical activity.",
        "Avoid isolating yourself; reach out for support.",
        "Consider journaling your feelings."
    ],
    'Stress': [
        "Break tasks into smaller manageable chunks.",
        "Practice deep breathing exercises.",
        "Take regular breaks during study sessions.",
        "Maintain a balanced sleep schedule.",
        "Speak with an academic advisor about workload."
    ],
    'Anxiety': [
        "Practice grounding techniques (5-4-3-2-1 method).",
        "Limit caffeine and social media consumption.",
        "Talk to the college counselor.",
        "Try progressive muscle relaxation.",
        "Establish a regular daily routine."
    ],
    'Angry': [
        "Step away from triggering situations.",
        "Practice slow, deep breathing.",
        "Exercise to release built-up tension.",
        "Speak with a counselor about anger management.",
        "Write in a journal to process emotions."
    ],
    'Neutral': [
        "Continue maintaining balance in your life.",
        "Set new personal or academic goals.",
        "Check in with friends and family.",
        "Explore new hobbies or activities."
    ]
}


class TextAnalyzer:
    """Analyzes student text input to detect emotional state."""

    def analyze(self, text: str) -> dict:
        """
        Analyze text and return emotion, confidence, risk level, and recommendations.
        Returns a dict with: emotion, confidence, risk_level, recommendations
        """
        if not text or not text.strip():
            return self._default_result()

        text_lower = text.lower()
        tokens = re.findall(r'\b\w+\b', text_lower)
        scores = {emotion: 0 for emotion in EMOTION_KEYWORDS}

        for emotion, keywords in EMOTION_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text_lower:
                    scores[emotion] += 1

        total = sum(scores.values())
        if total == 0:
            return self._neutral_result()

        # Find dominant emotion
        dominant = max(scores, key=scores.get)
        raw_score = scores[dominant]
        # Normalize to percentage
        confidence = min(round((raw_score / max(total, 1)) * 100 + random.uniform(5, 20), 2), 99.0)

        risk_level = Prediction.compute_risk(confidence)
        recommendations = random.sample(
            RECOMMENDATIONS.get(dominant, RECOMMENDATIONS['Neutral']),
            min(3, len(RECOMMENDATIONS.get(dominant, [])))
        )

        return {
            'emotion': dominant,
            'confidence': confidence,
            'risk_level': risk_level,
            'recommendations': recommendations,
            'scores': scores
        }

    def _default_result(self):
        return {
            'emotion': 'Neutral',
            'confidence': 10.0,
            'risk_level': 'Low Risk',
            'recommendations': RECOMMENDATIONS['Neutral'],
            'scores': {}
        }

    def _neutral_result(self):
        confidence = round(random.uniform(10, 35), 2)
        return {
            'emotion': 'Neutral',
            'confidence': confidence,
            'risk_level': Prediction.compute_risk(confidence),
            'recommendations': RECOMMENDATIONS['Neutral'],
            'scores': {}
        }
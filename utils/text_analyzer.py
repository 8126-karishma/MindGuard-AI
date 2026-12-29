"""
MindGuard - Text Emotion Analyzer

Current version:
- Keyword-based emotion detection
- Phrase-aware matching
- Consistent confidence scoring
- Emotion-specific recommendations

Note:
This is a rule-based baseline, not a trained ML model.
"""

import re
from models.prediction import Prediction


# --------------------------------------------------
# EMOTION KEYWORDS
# --------------------------------------------------

EMOTION_KEYWORDS = {
    "Happy": [
        "happy", "joy", "excited", "great", "wonderful",
        "amazing", "fantastic", "love", "glad", "cheerful",
        "delighted", "pleased", "content", "enjoy",
        "smile", "laugh", "fun", "good", "positive",
        "blessed", "grateful"
    ],

    "Sad": [
        "sad", "depressed", "unhappy", "miserable",
        "hopeless", "lonely", "cry", "tears", "pain",
        "hurt", "sorrow", "grief", "heartbreak",
        "empty", "lost", "worthless", "failure",
        "despair", "down", "blue"
    ],

    "Stress": [
        "stress", "stressed", "overwhelmed", "burden",
        "pressure", "deadline", "exam", "study",
        "tired", "exhausted", "workload", "busy",
        "can't cope", "too much", "demanding",
        "tense", "nervous", "restless", "burnout"
    ],

    "Anxiety": [
        "anxiety", "anxious", "worry", "worried",
        "fear", "scared", "panic", "nervous",
        "uneasy", "dread", "apprehensive",
        "uncertain", "what if", "overthink",
        "racing thoughts", "catastrophe",
        "phobia", "frightened"
    ],

    "Angry": [
        "angry", "anger", "furious", "mad",
        "rage", "irritated", "annoyed",
        "frustrated", "hate", "disgusted",
        "outraged", "hostile", "bitter",
        "resentment", "jealous", "envy",
        "aggressive", "violent", "explode"
    ],

    "Neutral": [
        "okay", "fine", "normal", "usual",
        "regular", "nothing", "just",
        "everyday", "average", "moderate",
        "alright", "so-so", "same as usual"
    ]
}


# --------------------------------------------------
# EMOTION RECOMMENDATIONS
# --------------------------------------------------

RECOMMENDATIONS = {
    "Happy": [
        "Keep up your positive energy.",
        "Share your happiness with people you trust.",
        "Try a creative activity.",
        "Celebrate your small achievements."
    ],

    "Sad": [
        "Consider talking to a trusted friend or family member.",
        "Try writing down your feelings.",
        "Take a short walk or engage in a relaxing activity.",
        "Reach out for support if sadness continues."
    ],

    "Stress": [
        "Break large tasks into smaller steps.",
        "Try a few minutes of slow breathing.",
        "Take regular breaks while studying.",
        "Maintain a healthy sleep routine."
    ],

    "Anxiety": [
        "Try the 5-4-3-2-1 grounding technique.",
        "Focus on what you can control right now.",
        "Talk to someone you trust.",
        "Try a relaxing daily routine."
    ],

    "Angry": [
        "Take a short break before responding.",
        "Try slow and steady breathing.",
        "Write down what is bothering you.",
        "Discuss your feelings calmly with someone you trust."
    ],

    "Neutral": [
        "Continue maintaining a balanced routine.",
        "Set small personal goals.",
        "Make time for hobbies and relaxation.",
        "Check in with friends and family."
    ]
}


# --------------------------------------------------
# TEXT ANALYZER CLASS
# --------------------------------------------------

class TextAnalyzer:

    def __init__(self):
        self.emotions = list(EMOTION_KEYWORDS.keys())

    def analyze(self, text: str) -> dict:
        """
        Analyze text and return:
        emotion, confidence, risk_level,
        recommendations and emotion scores.
        """

        # Validate input
        if not isinstance(text, str) or not text.strip():
            return self._default_result()

        text_lower = text.lower().strip()

        # Initialize scores
        scores = {
            emotion: 0
            for emotion in EMOTION_KEYWORDS
        }

        # Match complete words and phrases
        for emotion, keywords in EMOTION_KEYWORDS.items():

            for keyword in keywords:

                pattern = (
                    r"(?<!\w)"
                    + re.escape(keyword)
                    + r"(?!\w)"
                )

                matches = re.findall(pattern, text_lower)

                scores[emotion] += len(matches)

        # Find total matches
        total_score = sum(scores.values())

        # No matching emotion found
        if total_score == 0:
            return self._neutral_result(scores)

        # Find dominant emotion
        dominant_emotion = max(
            scores,
            key=scores.get
        )

        dominant_score = scores[dominant_emotion]

        # Calculate keyword-based score
        confidence = round(
            (dominant_score / total_score) * 100,
            2
        )

        # Calculate risk indicator
        risk_level = self._calculate_risk(
            dominant_emotion,
            confidence
        )

        # Get recommendations
        recommendations = RECOMMENDATIONS.get(
            dominant_emotion,
            RECOMMENDATIONS["Neutral"]
        )[:3]

        return {
            "emotion": dominant_emotion,
            "confidence": confidence,
            "risk_level": risk_level,
            "recommendations": recommendations,
            "scores": scores,
            "analysis_type": "Keyword-Based Text Analysis"
        }

    # --------------------------------------------------
    # RISK INDICATOR
    # --------------------------------------------------

    def _calculate_risk(self, emotion, confidence):

        if emotion in ["Sad", "Stress", "Anxiety", "Angry"]:

            if confidence >= 80:
                return "High Concern"

            elif confidence >= 50:
                return "Moderate Concern"

            return "Low Concern"

        return "Low Concern"

    # --------------------------------------------------
    # DEFAULT RESULT
    # --------------------------------------------------

    def _default_result(self):

        return {
            "emotion": "Neutral",
            "confidence": 0.0,
            "risk_level": "Low Concern",
            "recommendations": RECOMMENDATIONS["Neutral"][:3],
            "scores": {
                emotion: 0
                for emotion in EMOTION_KEYWORDS
            },
            "analysis_type": "Keyword-Based Text Analysis"
        }

    # --------------------------------------------------
    # NEUTRAL RESULT
    # --------------------------------------------------

    def _neutral_result(self, scores=None):

        return {
            "emotion": "Neutral",
            "confidence": 0.0,
            "risk_level": "Low Concern",
            "recommendations": RECOMMENDATIONS["Neutral"][:3],
            "scores": scores or {},
            "analysis_type": "Keyword-Based Text Analysis"
        }


# --------------------------------------------------
# TESTING
# --------------------------------------------------

if __name__ == "__main__":

    analyzer = TextAnalyzer()

    test_sentences = [
        "I am very happy today.",
        "I feel lonely and hopeless.",
        "I am stressed about my exams.",
        "I am worried about my future.",
        "I am very angry today.",
        "Today is a normal day."
    ]

    for sentence in test_sentences:

        result = analyzer.analyze(sentence)

        print("\nInput:", sentence)
        print("Emotion:", result["emotion"])
        print("Confidence:", result["confidence"])
        print("Risk:", result["risk_level"])
        print("Recommendations:", result["recommendations"])


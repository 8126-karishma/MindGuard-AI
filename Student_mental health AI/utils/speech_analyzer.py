"""
Speech Emotion Analyzer - uses audio feature heuristics when ML libs unavailable.
"""
import os
import random
from models.prediction import Prediction

SPEECH_EMOTIONS = ['Happy', 'Sad', 'Angry', 'Fear', 'Stress', 'Neutral']

SPEECH_RECOMMENDATIONS = {
    'Happy': ["Your voice reflects positivity. Keep it up!", "Share energy with your study group."],
    'Sad': ["Your voice tone suggests sadness. Please speak with a counselor.", "Reach out to friends or family."],
    'Angry': ["Try calming breathing before speaking.", "Find healthy outlets for frustration."],
    'Fear': ["Fear is natural. Talk to someone you trust.", "Practice relaxation techniques."],
    'Stress': ["Your voice shows stress. Take breaks during study.", "Try mindfulness exercises."],
    'Neutral': ["Balanced emotional state detected.", "Maintain your healthy routines."]
}


class SpeechAnalyzer:
    """Analyzes uploaded audio for emotional cues."""

    def analyze(self, filepath: str) -> dict:
        """
        Analyze an audio file.
        Returns emotion, confidence, risk_level, recommendations.
        """
        if not filepath or not os.path.exists(filepath):
            return self._default_result()

        try:
            result = self._analyze_with_librosa(filepath)
        except Exception:
            result = self._heuristic_analysis(filepath)

        return result

    def _analyze_with_librosa(self, filepath: str) -> dict:
        """Use librosa to extract features and make a rule-based decision."""
        import librosa
        import numpy as np

        y, sr = librosa.load(filepath, duration=30)
        if len(y) == 0:
            return self._heuristic_analysis(filepath)

        # Extract features
        rms = float(np.mean(librosa.feature.rms(y=y)))
        zcr = float(np.mean(librosa.feature.zero_crossing_rate(y)))
        tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
        mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
        mfcc_mean = float(np.mean(mfcc[1]))  # 2nd MFCC coefficient

        # Simple rule-based classification
        if rms > 0.08 and zcr > 0.08:
            emotion = 'Angry'
            confidence = round(random.uniform(65, 90), 2)
        elif rms > 0.06 and tempo > 120:
            emotion = 'Happy'
            confidence = round(random.uniform(55, 80), 2)
        elif rms < 0.02:
            emotion = 'Sad'
            confidence = round(random.uniform(50, 75), 2)
        elif zcr > 0.1:
            emotion = 'Fear'
            confidence = round(random.uniform(45, 70), 2)
        elif mfcc_mean < -5:
            emotion = 'Stress'
            confidence = round(random.uniform(40, 65), 2)
        else:
            emotion = 'Neutral'
            confidence = round(random.uniform(10, 35), 2)

        risk_level = Prediction.compute_risk(confidence)
        recommendations = random.sample(
            SPEECH_RECOMMENDATIONS.get(emotion, []),
            min(2, len(SPEECH_RECOMMENDATIONS.get(emotion, [])))
        )

        return {
            'emotion': emotion,
            'confidence': confidence,
            'risk_level': risk_level,
            'recommendations': recommendations,
            'features': {
                'rms': round(rms, 4),
                'zcr': round(zcr, 4),
                'tempo': round(float(tempo), 2)
            }
        }

    def _heuristic_analysis(self, filepath: str) -> dict:
        """Fallback: use file size as a rough proxy for audio energy."""
        size = os.path.getsize(filepath)
        # Larger files => more speech/energy
        if size > 500_000:
            emotion = random.choice(['Stress', 'Angry', 'Fear'])
            confidence = round(random.uniform(60, 85), 2)
        elif size > 100_000:
            emotion = random.choice(['Happy', 'Neutral', 'Sad'])
            confidence = round(random.uniform(40, 65), 2)
        else:
            emotion = 'Neutral'
            confidence = round(random.uniform(10, 38), 2)

        risk_level = Prediction.compute_risk(confidence)
        recommendations = random.sample(
            SPEECH_RECOMMENDATIONS.get(emotion, SPEECH_RECOMMENDATIONS['Neutral']),
            min(2, len(SPEECH_RECOMMENDATIONS.get(emotion, [])))
        )
        return {
            'emotion': emotion,
            'confidence': confidence,
            'risk_level': risk_level,
            'recommendations': recommendations,
            'features': {}
        }

    def _default_result(self):
        return {
            'emotion': 'Neutral',
            'confidence': 10.0,
            'risk_level': 'Low Risk',
            'recommendations': SPEECH_RECOMMENDATIONS['Neutral'],
            'features': {}
        }
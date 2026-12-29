
"""
MindGuard - Speech Emotion Analyzer

Features:
- Audio loading using Librosa
- Audio feature extraction
- Rule-based emotion estimation
- Consistent confidence scores
- Emotion-specific recommendations

Note:
This is an experimental baseline, not a trained
speech emotion recognition model.
"""

import os
import numpy as np

from models.prediction import Prediction


SPEECH_EMOTIONS = [
    "Happy",
    "Sad",
    "Angry",
    "Fear",
    "Stress",
    "Neutral"
]


SPEECH_RECOMMENDATIONS = {
    "Happy": [
        "Your audio features suggest positive vocal energy.",
        "Continue activities that make you happy.",
        "Share positive moments with people you trust."
    ],

    "Sad": [
        "Consider speaking with someone you trust.",
        "Try a relaxing activity.",
        "Take care of your emotional well-being."
    ],

    "Angry": [
        "Take a short break before responding.",
        "Try slow breathing exercises.",
        "Express your feelings calmly."
    ],

    "Fear": [
        "Try the 5-4-3-2-1 grounding technique.",
        "Talk to someone you trust.",
        "Focus on the present moment."
    ],

    "Stress": [
        "Take regular breaks.",
        "Try deep breathing exercises.",
        "Break large tasks into smaller steps."
    ],

    "Neutral": [
        "Continue maintaining a balanced routine.",
        "Make time for relaxation.",
        "Keep monitoring your emotional well-being."
    ]
}


class SpeechAnalyzer:
    """Analyzes audio features for possible emotional cues."""

    def analyze(self, filepath: str) -> dict:
        """
        Analyze an audio file.

        Returns:
            emotion
            confidence
            risk_level
            recommendations
            features
            analysis_status
        """

        if not filepath or not os.path.isfile(filepath):
            return self._error_result(
                "Audio file not found."
            )

        try:
            return self._analyze_with_librosa(filepath)

        except ImportError:
            return self._error_result(
                "Librosa is not installed. Install it using pip."
            )

        except Exception as error:
            return self._error_result(
                f"Audio analysis failed: {str(error)}"
            )

    # --------------------------------------------------
    # AUDIO ANALYSIS
    # --------------------------------------------------

    def _analyze_with_librosa(self, filepath):

        import librosa

        audio, sample_rate = librosa.load(
            filepath,
            sr=22050,
            mono=True,
            duration=30
        )

        if len(audio) == 0:
            return self._error_result(
                "Audio file is empty."
            )

        # Extract audio features

        rms = float(
            np.mean(
                librosa.feature.rms(y=audio)
            )
        )

        zcr = float(
            np.mean(
                librosa.feature.zero_crossing_rate(y=audio)
            )
        )

        spectral_centroid = float(
            np.mean(
                librosa.feature.spectral_centroid(
                    y=audio,
                    sr=sample_rate
                )
            )
        )

        mfcc = librosa.feature.mfcc(
            y=audio,
            sr=sample_rate,
            n_mfcc=13
        )

        mfcc_mean = float(np.mean(mfcc))

        pitch_values = librosa.yin(
            audio,
            fmin=65,
            fmax=400,
            sr=sample_rate
        )

        pitch_mean = float(np.mean(pitch_values))

        features = {
            "rms": round(rms, 4),
            "zero_crossing_rate": round(zcr, 4),
            "spectral_centroid": round(
                spectral_centroid, 2
            ),
            "mfcc_mean": round(mfcc_mean, 4),
            "pitch_mean": round(pitch_mean, 2)
        }

        # Estimate emotion using experimental rules

        emotion, confidence = self._classify_emotion(
            rms,
            zcr,
            spectral_centroid,
            pitch_mean
        )

        risk_level = self._calculate_risk(
            emotion,
            confidence
        )

        return {
            "emotion": emotion,
            "confidence": confidence,
            "risk_level": risk_level,
            "recommendations": SPEECH_RECOMMENDATIONS[emotion],
            "features": features,
            "analysis_status": "success",
            "analysis_type": "Rule-Based Audio Analysis"
        }

    # --------------------------------------------------
    # EXPERIMENTAL CLASSIFICATION
    # --------------------------------------------------

    def _classify_emotion(
        self,
        rms,
        zcr,
        spectral_centroid,
        pitch_mean
    ):

        # Very low energy may indicate quiet speech.
        # It does not establish sadness.

        if rms < 0.005:
            return "Neutral", 35.0

        if rms > 0.08 and zcr > 0.10:
            return "Angry", 60.0

        if (
            rms > 0.04
            and pitch_mean > 190
            and spectral_centroid > 2000
        ):
            return "Happy", 55.0

        if (
            pitch_mean > 180
            and zcr > 0.08
        ):
            return "Fear", 50.0

        if (
            rms < 0.025
            and pitch_mean < 150
        ):
            return "Sad", 45.0

        if rms > 0.035:
            return "Stress", 45.0

        return "Neutral", 40.0

    # --------------------------------------------------
    # RISK INDICATOR
    # --------------------------------------------------

    def _calculate_risk(self, emotion, confidence):

        if emotion in [
            "Sad",
            "Angry",
            "Fear",
            "Stress"
        ]:

            if confidence >= 80:
                return "High Concern"

            elif confidence >= 50:
                return "Moderate Concern"

        return "Low Concern"

    # --------------------------------------------------
    # ERROR RESULT
    # --------------------------------------------------

    def _error_result(self, message):

        return {
            "emotion": "Unavailable",
            "confidence": 0.0,
            "risk_level": "Not Assessed",
            "recommendations": [],
            "features": {},
            "analysis_status": "error",
            "error": message
        }

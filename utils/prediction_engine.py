
"""
MindGuard - Prediction Engine
Orchestrates text, speech, behaviour and multimodal analysis.

Speech handling:
- Detects common uploaded audio formats.
- Preserves the original audio extension.
- Converts browser WebM/M4A audio to WAV using FFmpeg when available.
- Handles missing or invalid audio safely.
- Does not save failed speech analysis as a prediction.
"""

import os
import shutil
import subprocess
import tempfile

from utils.text_analyzer import TextAnalyzer
from utils.speech_analyzer import SpeechAnalyzer
from utils.behavior_analyzer import BehaviorAnalyzer
from models.prediction import Prediction


# ---------------------------------------------------------
# ANALYZER INSTANCES
# ---------------------------------------------------------

text_analyzer = TextAnalyzer()
speech_analyzer = SpeechAnalyzer()
behavior_analyzer = BehaviorAnalyzer()


# ---------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------

def _is_high_risk(risk_level):
    """Support the risk labels used by different analyzers."""
    return str(risk_level).strip().lower() in (
        "high risk",
        "high concern"
    )


def _get_speech_error(message):
    """Return a consistent speech-analysis error result."""
    if hasattr(speech_analyzer, "_error_result"):
        return speech_analyzer._error_result(message)

    return {
        "emotion": "Unavailable",
        "confidence": 0.0,
        "risk_level": "Not Assessed",
        "recommendations": [],
        "features": {},
        "analysis_status": "error",
        "error": message
    }


def _detect_audio_extension(audio_data):
    """
    Detect audio format from file signature.

    Browser recordings commonly use WebM/Opus.
    Do not assume every uploaded recording is WAV.
    """
    if not audio_data:
        return ".wav"

    header = audio_data[:32]

    if header.startswith(b"RIFF") and header[8:12] == b"WAVE":
        return ".wav"

    if header.startswith(b"OggS"):
        return ".ogg"

    if header.startswith(b"ID3"):
        return ".mp3"

    # MP3 files can also start with an MPEG frame sync.
    if len(header) >= 2 and header[0] == 0xFF:
        if (header[1] & 0xE0) == 0xE0:
            return ".mp3"

    # WebM and Matroska files use the EBML signature.
    if header.startswith(b"\x1a\x45\xdf\xa3"):
        return ".webm"

    # MP4/M4A files normally contain an ftyp box.
    if b"ftyp" in header:
        if b"M4A" in header:
            return ".m4a"
        return ".mp4"

    # Unknown format: let the audio library attempt to decode it.
    return ".wav"


def _convert_audio_to_wav(source_path):
    """
    Convert an audio file to WAV using FFmpeg.

    Returns the WAV path if conversion succeeds.
    Returns None if FFmpeg is unavailable or conversion fails.
    """
    ffmpeg_path = shutil.which("ffmpeg")

    if not ffmpeg_path:
        return None

    output_file = tempfile.NamedTemporaryFile(
        suffix=".wav",
        delete=False
    )
    output_path = output_file.name
    output_file.close()

    try:
        command = [
            ffmpeg_path,
            "-y",
            "-i", source_path,
            "-vn",
            "-ac", "1",
            "-ar", "22050",
            "-acodec", "pcm_s16le",
            output_path
        ]

        process = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=60
        )

        if process.returncode == 0 and os.path.getsize(output_path) > 44:
            return output_path

        if os.path.exists(output_path):
            os.remove(output_path)

        return None

    except (subprocess.SubprocessError, OSError):
        if os.path.exists(output_path):
            os.remove(output_path)
        return None


# ---------------------------------------------------------
# PREDICTION ENGINE CLASS
# ---------------------------------------------------------

class PredictionEngine:
    """Combines individual analyzers to produce predictions."""

    EMOTION_DISTRESS = {
        "Happy": 0,
        "Neutral": 20,
        "Sad": 60,
        "Stress": 55,
        "Anxiety": 65,
        "Angry": 60,
        "Fear": 70
    }

    # -----------------------------------------------------
    # TEXT ANALYSIS
    # -----------------------------------------------------

    def analyze_text(self, text: str, student_id: int, db) -> dict:
        result = text_analyzer.analyze(text)

        pred_id = db.save_prediction(
            student_id=student_id,
            prediction_type="text",
            final_emotion=result["emotion"],
            risk_level=result["risk_level"],
            confidence_score=result["confidence"],
            text_emotion=result["emotion"],
            input_text=text[:500] if text else None,
            recommendations="; ".join(
                result.get("recommendations", [])
            )
        )

        if _is_high_risk(result["risk_level"]):
            db.create_alert(
                student_id=student_id,
                message=(
                    "High Risk detected via Text Analysis: "
                    f"{result['emotion']} "
                    f"({result['confidence']}% confidence)"
                ),
                severity="High"
            )

        result["prediction_id"] = pred_id
        return result

    # -----------------------------------------------------
    # SPEECH ANALYSIS
    # -----------------------------------------------------

    def analyze_speech(self, filepath: str, student_id: int, db) -> dict:
        """Analyze an existing audio file and save successful results."""

        if not filepath or not os.path.isfile(filepath):
            return _get_speech_error("Audio file not found.")

        result = speech_analyzer.analyze(filepath)

        if result.get("analysis_status") == "error":
            return result

        pred_id = db.save_prediction(
            student_id=student_id,
            prediction_type="speech",
            final_emotion=result["emotion"],
            risk_level=result["risk_level"],
            confidence_score=result["confidence"],
            speech_emotion=result["emotion"],
            recommendations="; ".join(
                result.get("recommendations", [])
            )
        )

        if _is_high_risk(result["risk_level"]):
            db.create_alert(
                student_id=student_id,
                message=(
                    "High Risk detected via Speech Analysis: "
                    f"{result['emotion']} "
                    f"({result['confidence']}% confidence)"
                ),
                severity="High"
            )

        result["prediction_id"] = pred_id
        return result

    # -----------------------------------------------------
    # BEHAVIOUR ANALYSIS
    # -----------------------------------------------------

    def analyze_behavior(
        self,
        student_id: int,
        db,
        attendance,
        cgpa,
        stress_level,
        sleep_hours,
        social_activity
    ) -> dict:

        result = behavior_analyzer.analyze(
            attendance,
            cgpa,
            stress_level,
            sleep_hours,
            social_activity
        )

        pred_id = db.save_prediction(
            student_id=student_id,
            prediction_type="behavior",
            final_emotion=result["emotion"],
            risk_level=result["risk_level"],
            confidence_score=result["confidence"],
            behavior_emotion=result["emotion"],
            recommendations="; ".join(
                result.get("recommendations", [])
            )
        )

        if _is_high_risk(result["risk_level"]):
            db.create_alert(
                student_id=student_id,
                message=(
                    "High Risk detected via Behaviour Analysis: "
                    f"{result['emotion']} "
                    f"(score {result.get('behavior_score', 'N/A')})"
                ),
                severity="High"
            )

        result["prediction_id"] = pred_id
        return result

    # -----------------------------------------------------
    # MULTIMODAL ANALYSIS
    # -----------------------------------------------------

    def analyze_multimodal(
        self,
        student_id: int,
        db,
        text=None,
        audio_path=None,
        attendance=None,
        cgpa=None,
        stress_level=None,
        sleep_hours=None,
        social_activity=None
    ) -> dict:

        results = {}
        modality_weights = []

        if text:
            text_result = text_analyzer.analyze(text)
            results["text"] = text_result

            if text_result.get("analysis_status") != "error":
                modality_weights.append((
                    "text",
                    text_result["emotion"],
                    text_result["confidence"]
                ))

        if audio_path:
            speech_result = speech_analyzer.analyze(audio_path)
            results["speech"] = speech_result

            if speech_result.get("analysis_status") != "error":
                modality_weights.append((
                    "speech",
                    speech_result["emotion"],
                    speech_result["confidence"]
                ))

        behavior_inputs = [
            attendance,
            cgpa,
            stress_level,
            sleep_hours,
            social_activity
        ]

        if all(value is not None for value in behavior_inputs):
            behavior_result = behavior_analyzer.analyze(
                attendance,
                cgpa,
                stress_level,
                sleep_hours,
                social_activity
            )

            results["behavior"] = behavior_result

            if behavior_result.get("analysis_status") != "error":
                modality_weights.append((
                    "behavior",
                    behavior_result["emotion"],
                    behavior_result["confidence"]
                ))

        if not modality_weights:
            return {
                "error": "No valid modalities provided.",
                "modality_results": results
            }

        avg_confidence = (
            sum(item[2] for item in modality_weights)
            / len(modality_weights)
        )

        emotion_votes = {}

        for _, emotion, confidence in modality_weights:
            if emotion:
                emotion_votes[emotion] = (
                    emotion_votes.get(emotion, 0) + confidence
                )

        final_emotion = (
            max(emotion_votes, key=emotion_votes.get)
            if emotion_votes else "Neutral"
        )

        risk_level = Prediction.compute_risk(avg_confidence)

        all_recommendations = []

        for result in results.values():
            all_recommendations.extend(
                result.get("recommendations", [])
            )

        all_recommendations = list(
            dict.fromkeys(all_recommendations)
        )[:5]

        pred_id = db.save_prediction(
            student_id=student_id,
            prediction_type="multimodal",
            final_emotion=final_emotion,
            risk_level=risk_level,
            confidence_score=round(avg_confidence, 2),
            text_emotion=results.get("text", {}).get("emotion"),
            speech_emotion=results.get("speech", {}).get("emotion"),
            behavior_emotion=results.get("behavior", {}).get("emotion"),
            input_text=text[:300] if text else None,
            recommendations="; ".join(all_recommendations)
        )

        if _is_high_risk(risk_level):
            db.create_alert(
                student_id=student_id,
                message=(
                    "High Risk detected by Multimodal Analysis. "
                    f"Emotion: {final_emotion}. "
                    "Human counselor review is recommended."
                ),
                severity="Critical"
            )

        return {
            "final_emotion": final_emotion,
            "confidence": round(avg_confidence, 2),
            "risk_level": risk_level,
            "recommendations": all_recommendations,
            "modality_results": results,
            "prediction_id": pred_id
        }


# ---------------------------------------------------------
# MODULE-LEVEL FUNCTIONS USED DIRECTLY BY app.py
# ---------------------------------------------------------

EMOTIONS = Prediction.EMOTIONS

EMOTION_COLORS = {
    "Happy": "success",
    "Neutral": "secondary",
    "Sad": "primary",
    "Stress": "warning",
    "Anxiety": "warning",
    "Angry": "danger",
    "Fear": "danger"
}

RISK_BADGE_CLASSES = {
    "Low Risk": "success",
    "Medium Risk": "warning",
    "High Risk": "danger",
    "High Concern": "danger",
    "Moderate Concern": "warning",
    "Not Assessed": "secondary"
}


def get_emotion_color(emotion):
    return EMOTION_COLORS.get(emotion, "secondary")


def get_risk_badge_class(risk_level):
    return RISK_BADGE_CLASSES.get(risk_level, "secondary")


def analyze_text_emotion(text: str) -> dict:
    return text_analyzer.analyze(text)


def analyze_speech_emotion(
    audio_data: bytes = None,
    duration: float = None
) -> dict:
    """
    Analyze uploaded audio bytes.

    Detects the actual file type instead of always naming
    browser-recorded audio as WAV.
    """

    if not audio_data:
        return _get_speech_error("No audio data was received.")

    if not isinstance(audio_data, bytes):
        try:
            audio_data = bytes(audio_data)
        except (TypeError, ValueError):
            return _get_speech_error("Invalid audio data.")

    if len(audio_data) < 100:
        return _get_speech_error("Audio recording is empty or too short.")

    source_path = None
    converted_path = None

    try:
        extension = _detect_audio_extension(audio_data)

        with tempfile.NamedTemporaryFile(
            suffix=extension,
            delete=False
        ) as tmp:
            tmp.write(audio_data)
            source_path = tmp.name

        analysis_path = source_path

        # Browser recordings are often WebM/Opus.
        # Convert formats that may not be directly supported by Librosa.
        if extension in (".webm", ".m4a", ".mp4"):
            converted_path = _convert_audio_to_wav(source_path)

            if converted_path:
                analysis_path = converted_path

        result = speech_analyzer.analyze(analysis_path)

        if not isinstance(result, dict):
            return _get_speech_error(
                "SpeechAnalyzer returned None or invalid data."
            )

        # If conversion was unavailable or failed, the analyzer
        # may still be able to decode the original file.
        if result.get("analysis_status") == "error":
            result.setdefault(
                "error",
                "Could not decode the uploaded audio. "
                "Check the audio format and FFmpeg installation."
            )

        return result

    except Exception as error:
        return _get_speech_error(
            f"Speech analysis failed: {str(error)}"
        )

    finally:
        for path in (source_path, converted_path):
            if path and os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    pass


def analyze_behavior(data: dict) -> dict:
    """
    Website-compatible behaviour analysis.
    Validates student data before calling BehaviorAnalyzer.
    """

    try:
        attendance = float(data.get("attendance_score") or 75)

        cgpa_value = data.get("cgpa")

        if cgpa_value is not None:
            cgpa = float(cgpa_value)
        else:
            assignment_score = float(
                data.get("assignment_score") or 70
            )
            cgpa = assignment_score / 10

        stress_value = float(
            data.get("stress_level")
            if data.get("stress_level") is not None
            else 5
        )

        sleep = float(
            data.get("sleep_hours")
            if data.get("sleep_hours") is not None
            else 7
        )

        social_value = float(
            data.get("social_interaction")
            if data.get("social_interaction") is not None
            else 5
        )

        # Stress and social activity must be whole numbers.
        if not stress_value.is_integer():
            raise ValueError("Stress level must be a whole number.")

        if not social_value.is_integer():
            raise ValueError("Social activity must be a whole number.")

        stress = int(stress_value)
        social = int(social_value)

        # Validate stress before calling BehaviorAnalyzer.
        if not 1 <= stress <= 10:
            raise ValueError(
                f"Stored stress level is {stress}. "
                "The accepted range is 1 to 10. "
                "Please update the student's profile."
            )

        if not 1 <= social <= 10:
            raise ValueError(
                "Social activity must be between 1 and 10."
            )

        result = behavior_analyzer.analyze(
            attendance=attendance,
            cgpa=cgpa,
            stress_level=stress,
            sleep_hours=sleep,
            social_activity=social
        )

        result["emotion_tendency"] = result.get(
            "emotion_tendency",
            result.get("emotion", "Neutral")
        )

        result["emotion"] = result["emotion_tendency"]
        result["analysis_status"] = "success"

        return result

    except (TypeError, ValueError) as error:
        print("[BEHAVIOR ANALYSIS ERROR]", str(error))

        return {
            "emotion": "Unavailable",
            "emotion_tendency": "Unavailable",
            "confidence": 0.0,
            "risk_level": "Not Assessed",
            "recommendations": [],
            "analysis_status": "error",
            "error": str(error)
        }



def fuse_multimodal(
    text_result=None,
    speech_result=None,
    behavior_result=None
) -> dict:

    emotion_signals = []

    # Helper: add only valid emotion signals
    def add_signal(emotion, confidence):
        if not emotion or str(emotion).lower() in (
            "unavailable", "unknown", "none"
        ):
            return

        try:
            confidence = float(confidence or 0)
        except (TypeError, ValueError):
            return

        if not 0 <= confidence <= 100:
            return

        emotion_signals.append((str(emotion), confidence))

    # -------------------------------------------------
    # 1. DIRECT TEXT ANALYSIS
    # -------------------------------------------------
    if (
        text_result
        and text_result.get("analysis_status") != "error"
    ):
        add_signal(
            text_result.get("emotion"),
            text_result.get("confidence", 0)
        )

    # -------------------------------------------------
    # 2. SPEECH VOICE EMOTION
    # -------------------------------------------------
    if (
        speech_result
        and speech_result.get("analysis_status") != "error"
    ):
        add_signal(
            speech_result.get("voice_emotion")
            or speech_result.get("emotion"),
            speech_result.get("voice_confidence")
            or speech_result.get("confidence", 0)
        )

        # Include emotion detected from speech transcription
        add_signal(
            speech_result.get("text_emotion"),
            speech_result.get("text_confidence", 0)
        )

    # -------------------------------------------------
    # 3. BEHAVIOR ANALYSIS
    # -------------------------------------------------
    if (
        behavior_result
        and behavior_result.get("analysis_status") != "error"
    ):
        add_signal(
            behavior_result.get("emotion_tendency")
            or behavior_result.get("emotion"),
            behavior_result.get("confidence", 0)
        )

    # -------------------------------------------------
    # 4. NO VALID DATA
    # -------------------------------------------------
    if not emotion_signals:
        return {
            "final_emotion": "Neutral",
            "final_confidence": 0.0,
            "risk_level": "Low Risk",
            "recommendation": "No valid data provided for analysis.",
            "signals_used": 0
        }

    # -------------------------------------------------
    # 5. AVERAGE CONFIDENCE
    # -------------------------------------------------
    avg_confidence = (
        sum(confidence for _, confidence in emotion_signals)
        / len(emotion_signals)
    )

    # -------------------------------------------------
    # 6. CONFIDENCE-WEIGHTED EMOTION VOTING
    # -------------------------------------------------
    emotion_votes = {}

    for emotion, confidence in emotion_signals:
        emotion_votes[emotion] = (
            emotion_votes.get(emotion, 0) + confidence
        )

    final_emotion = max(
        emotion_votes,
        key=emotion_votes.get
    )

    # -------------------------------------------------
    # 7. RISK CALCULATION
    # -------------------------------------------------
    risk_level = Prediction.compute_emotion_risk(
        [emotion for emotion, confidence in emotion_signals]
    )
    # -------------------------------------------------
    # 8. RECOMMENDATION
    # -------------------------------------------------
    recommendation = (
        f"Combined analysis across {len(emotion_signals)} "
        f"emotion signal(s) points to '{final_emotion}'. "
        "Continue routine wellbeing monitoring."
    )

    # -------------------------------------------------
    # 9. FINAL RESULT
    # -------------------------------------------------
    return {
        "final_emotion": final_emotion,
        "final_confidence": round(avg_confidence, 2),
        "risk_level": risk_level,
        "recommendation": recommendation,
        "signals_used": len(emotion_signals)
    }


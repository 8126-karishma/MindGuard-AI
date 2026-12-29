"""
Prediction Engine - orchestrates multi-modal analysis and risk aggregation.
"""
from utils.text_analyzer import TextAnalyzer
from utils.speech_analyzer import SpeechAnalyzer
from utils.behavior_analyzer import BehaviorAnalyzer
from models.prediction import Prediction
import os

text_analyzer = TextAnalyzer()
speech_analyzer = SpeechAnalyzer()
behavior_analyzer = BehaviorAnalyzer()


class PredictionEngine:
    """Combines individual analyzers to produce final multi-modal predictions."""

    # Emotion→score mapping for weighted averaging
    EMOTION_DISTRESS = {
        'Happy': 0, 'Neutral': 20, 'Sad': 60,
        'Stress': 55, 'Anxiety': 65, 'Angry': 60, 'Fear': 70
    }

    def analyze_text(self, text: str, student_id: int, db) -> dict:
        result = text_analyzer.analyze(text)
        pred_id = db.save_prediction(
            student_id=student_id,
            prediction_type='text',
            final_emotion=result['emotion'],
            risk_level=result['risk_level'],
            confidence_score=result['confidence'],
            text_emotion=result['emotion'],
            input_text=text[:500] if text else None,
            recommendations='; '.join(result.get('recommendations', []))
        )
        if result['risk_level'] == 'High Risk':
            db.create_alert(
                student_id=student_id,
                message=f"High Risk detected via Text Analysis: {result['emotion']} "
                        f"({result['confidence']}% confidence)",
                severity='High'
            )
        result['prediction_id'] = pred_id
        return result

    def analyze_speech(self, filepath: str, student_id: int, db) -> dict:
        result = speech_analyzer.analyze(filepath)
        pred_id = db.save_prediction(
            student_id=student_id,
            prediction_type='speech',
            final_emotion=result['emotion'],
            risk_level=result['risk_level'],
            confidence_score=result['confidence'],
            speech_emotion=result['emotion'],
            recommendations='; '.join(result.get('recommendations', []))
        )
        if result['risk_level'] == 'High Risk':
            db.create_alert(
                student_id=student_id,
                message=f"High Risk detected via Speech Analysis: {result['emotion']} "
                        f"({result['confidence']}% confidence)",
                severity='High'
            )
        result['prediction_id'] = pred_id
        return result

    def analyze_behavior(self, student_id: int, db,
                         attendance, cgpa, stress_level,
                         sleep_hours, social_activity) -> dict:
        result = behavior_analyzer.analyze(
            attendance, cgpa, stress_level, sleep_hours, social_activity
        )
        pred_id = db.save_prediction(
            student_id=student_id,
            prediction_type='behavior',
            final_emotion=result['emotion'],
            risk_level=result['risk_level'],
            confidence_score=result['confidence'],
            behavior_emotion=result['emotion'],
            recommendations='; '.join(result.get('recommendations', []))
        )
        if result['risk_level'] == 'High Risk':
            db.create_alert(
                student_id=student_id,
                message=f"High Risk detected via Behaviour Analysis: {result['emotion']} "
                        f"(score {result['behavior_score']})",
                severity='High'
            )
        result['prediction_id'] = pred_id
        return result

    def analyze_multimodal(self, student_id: int, db,
                           text=None, audio_path=None,
                           attendance=None, cgpa=None,
                           stress_level=None, sleep_hours=None,
                           social_activity=None) -> dict:
        """Run all available modalities and combine results."""
        results = {}
        modality_weights = []

        if text:
            tr = text_analyzer.analyze(text)
            results['text'] = tr
            modality_weights.append(('text', tr['emotion'], tr['confidence']))

        if audio_path:
            sr = speech_analyzer.analyze(audio_path)
            results['speech'] = sr
            modality_weights.append(('speech', sr['emotion'], sr['confidence']))

        if all(v is not None for v in [attendance, cgpa, stress_level, sleep_hours, social_activity]):
            br = behavior_analyzer.analyze(
                attendance, cgpa, stress_level, sleep_hours, social_activity
            )
            results['behavior'] = br
            modality_weights.append(('behavior', br['emotion'], br['confidence']))

        if not modality_weights:
            return {'error': 'No modalities provided'}

        # Weighted combination
        avg_confidence = sum(w[2] for w in modality_weights) / len(modality_weights)
        # Vote on final emotion
        emotion_votes = {}
        for _, em, conf in modality_weights:
            emotion_votes[em] = emotion_votes.get(em, 0) + conf
        final_emotion = max(emotion_votes, key=emotion_votes.get)

        risk_level = Prediction.compute_risk(avg_confidence)

        # Gather all recommendations
        all_recs = []
        for modal_result in results.values():
            all_recs.extend(modal_result.get('recommendations', []))
        all_recs = list(dict.fromkeys(all_recs))[:5]  # deduplicate, limit

        pred_id = db.save_prediction(
            student_id=student_id,
            prediction_type='multimodal',
            final_emotion=final_emotion,
            risk_level=risk_level,
            confidence_score=round(avg_confidence, 2),
            text_emotion=results.get('text', {}).get('emotion'),
            speech_emotion=results.get('speech', {}).get('emotion'),
            behavior_emotion=results.get('behavior', {}).get('emotion'),
            input_text=text[:300] if text else None,
            recommendations='; '.join(all_recs)
        )

        if risk_level == 'High Risk':
            db.create_alert(
                student_id=student_id,
                message=f"CRITICAL: High Risk confirmed by Multi-Modal Analysis. "
                        f"Emotion: {final_emotion} ({avg_confidence:.1f}% confidence). "
                        f"Immediate counselor review recommended.",
                severity='Critical'
            )

        return {
            'final_emotion': final_emotion,
            'confidence': round(avg_confidence, 2),
            'risk_level': risk_level,
            'recommendations': all_recs,
            'modality_results': results,
            'prediction_id': pred_id
        }
    
# ─── Module-level function API (used directly by app.py) ──────────────────

EMOTIONS = Prediction.EMOTIONS

EMOTION_COLORS = {
    'Happy': 'success', 'Neutral': 'secondary', 'Sad': 'primary',
    'Stress': 'warning', 'Anxiety': 'warning', 'Angry': 'danger', 'Fear': 'danger',
}

RISK_BADGE_CLASSES = {
    'Low Risk': 'success', 'Medium Risk': 'warning', 'High Risk': 'danger',
}


def get_emotion_color(emotion):
    """Bootstrap-style color name for a given emotion."""
    return EMOTION_COLORS.get(emotion, 'secondary')


def get_risk_badge_class(risk_level):
    """Bootstrap-style badge class for a given risk level."""
    return RISK_BADGE_CLASSES.get(risk_level, 'secondary')


def analyze_text_emotion(text: str) -> dict:
    """Pure text-emotion analysis (no DB write) - used by app.py routes."""
    return text_analyzer.analyze(text)


def analyze_speech_emotion(audio_data: bytes = None, duration: float = None) -> dict:
    """
    Pure speech-emotion analysis (no DB write) - used by app.py routes.
    Accepts raw audio bytes (as uploaded via a form) instead of a filepath.
    """
    import tempfile

    if not audio_data:
        return speech_analyzer._default_result()

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
            tmp.write(audio_data)
            tmp_path = tmp.name
        return speech_analyzer.analyze(tmp_path)
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


def analyze_behavior(data: dict) -> dict:
    """
    Score a student's self-reported behavior data.
    Expects keys: attendance_score, assignment_score, participation_score,
    sleep_hours, exercise_frequency, social_interaction, stress_level, mood_rating
    Returns: emotion_tendency, risk_level, confidence, recommendations
    """
    attendance = data.get('attendance_score', 75)
    assignment = data.get('assignment_score', 70)
    participation = data.get('participation_score', 70)
    sleep_hours = data.get('sleep_hours', 7)
    exercise = data.get('exercise_frequency', 3)
    social = data.get('social_interaction', 5)
    stress = data.get('stress_level', 5)
    mood = data.get('mood_rating', 5)

    score = 0
    if attendance < 50: score += 25
    elif attendance < 75: score += 12
    else: score -= 5

    if assignment < 50: score += 15
    elif assignment < 75: score += 7

    if participation < 50: score += 10

    score += stress * 5
    score += (10 - mood) * 3
    score += (10 - social) * 2

    if sleep_hours < 5: score += 15
    elif sleep_hours < 6: score += 8
    elif sleep_hours > 9: score += 5

    if exercise < 2: score += 8

    score = max(0, min(score, 100))

    if score >= 75:
        emotion = 'Anxiety'
    elif score >= 55:
        emotion = 'Stress'
    elif score >= 30:
        emotion = 'Neutral'
    else:
        emotion = 'Happy'

    confidence = round(score, 2)
    risk_level = Prediction.compute_risk(confidence)

    recs_map = {
        'Happy': ["Great balance — keep up the routine!", "Consider mentoring a peer."],
        'Neutral': ["Balanced but room to improve — set a small weekly goal.", "Keep an eye on sleep and attendance."],
        'Stress': ["Break tasks into smaller chunks.", "Talk to an academic advisor about workload.", "Prioritize consistent sleep."],
        'Anxiety': ["Consider speaking with a campus counselor.", "Try grounding or breathing exercises.", "Reconnect with friends or a club."],
    }

    return {
        'emotion_tendency': emotion,
        'risk_level': risk_level,
        'confidence': confidence,
        'behavior_score': score,
        'recommendations': recs_map.get(emotion, recs_map['Neutral']),
    }


def fuse_multimodal(text_result=None, speech_result=None, behavior_result=None) -> dict:
    """
    Combine up to three modality results into one final prediction.
    Each result dict should contain an 'emotion' (or 'emotion_tendency') key
    plus a 'confidence' key.
    """
    modality_weights = []

    if text_result:
        modality_weights.append((text_result.get('emotion'), text_result.get('confidence', 0)))
    if speech_result:
        modality_weights.append((speech_result.get('emotion'), speech_result.get('confidence', 0)))
    if behavior_result:
        modality_weights.append((
            behavior_result.get('emotion_tendency') or behavior_result.get('emotion'),
            behavior_result.get('confidence', 0)
        ))

    if not modality_weights:
        return {
            'final_emotion': 'Neutral',
            'final_confidence': 0.0,
            'risk_level': 'Low Risk',
            'recommendation': 'No data provided for analysis.',
        }

    avg_confidence = sum(c for _, c in modality_weights) / len(modality_weights)

    emotion_votes = {}
    for emotion, conf in modality_weights:
        if emotion:
            emotion_votes[emotion] = emotion_votes.get(emotion, 0) + conf
    final_emotion = max(emotion_votes, key=emotion_votes.get) if emotion_votes else 'Neutral'

    risk_level = Prediction.compute_risk(avg_confidence)
    recommendation = (
        f"Combined analysis across {len(modality_weights)} modality(ies) points to "
        f"'{final_emotion}' with {risk_level.lower()}. "
        + ("Immediate counselor review is recommended." if risk_level == 'High Risk'
           else "Continue routine monitoring.")
    )

    return {
        'final_emotion': final_emotion,
        'final_confidence': round(avg_confidence, 2),
        'risk_level': risk_level,
        'recommendation': recommendation,
    }
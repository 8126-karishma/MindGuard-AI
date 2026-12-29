
"""
MindGuard - Local Speech-to-Text
Uses Faster-Whisper locally on the computer.
"""

import os
import tempfile

_model = None


def get_whisper_model():
    """Load the English model once and reuse it."""
    global _model

    if _model is None:
        from faster_whisper import WhisperModel

        print("[TRANSCRIPTION] Loading Faster-Whisper base.en model...")

        _model = WhisperModel(
            "base.en",
            device="cpu",
            compute_type="int8",
            cpu_threads=4,
            num_workers=1
        )

        print("[TRANSCRIPTION] Model loaded successfully.")

    return _model


def transcribe_audio_bytes(audio_data, filename="", mimetype=""):
    """
    Convert uploaded audio bytes into English text.

    Returns the transcribed sentence.
    Audio is processed locally.
    """

    if not audio_data:
        raise ValueError("No audio data received.")

    if len(audio_data) < 100:
        raise ValueError("Audio recording is empty or too short.")

    extension = os.path.splitext(filename or "")[1].lower()

    if extension not in (
        ".wav", ".webm", ".mp3", ".ogg",
        ".m4a", ".mp4", ".flac"
    ):
        mime_extensions = {
            "audio/webm": ".webm",
            "audio/wav": ".wav",
            "audio/x-wav": ".wav",
            "audio/mpeg": ".mp3",
            "audio/mp3": ".mp3",
            "audio/ogg": ".ogg",
            "audio/mp4": ".m4a",
            "audio/x-m4a": ".m4a",
            "audio/flac": ".flac"
        }

        extension = mime_extensions.get(
            (mimetype or "").split(";")[0].lower(),
            ".webm"
        )

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=extension,
            delete=False
        ) as temp:
            temp.write(audio_data)
            temp_path = temp.name

        model = get_whisper_model()

        segments, info = model.transcribe(
            temp_path,
            language="en",
            beam_size=3,
            vad_filter=True,
            condition_on_previous_text=False
        )

        transcript = " ".join(
            segment.text.strip()
            for segment in segments
            if segment.text.strip()
        ).strip()

        if not transcript:
            raise ValueError(
                "No speech detected. Please record again."
            )

        print("[TRANSCRIPTION] Text:", transcript)

        return transcript

    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass

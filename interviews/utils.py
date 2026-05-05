# interviews/utils.py

import subprocess
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# Load Whisper model once at module level (not on every request)
_whisper_model = None

def _get_whisper_model():
    global _whisper_model
    if _whisper_model is None:
        try:
            import whisper
            _whisper_model = whisper.load_model("tiny")
        except ImportError:
            logger.error("openai-whisper is not installed. Video transcription will be unavailable.")
            _whisper_model = None
    return _whisper_model

def analyze_video(video_path):
    # 1. Get duration via ffprobe (with error handling)
    duration = 0.0
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(video_path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=30
        )
        duration = float(result.stdout.strip())
    except (ValueError, TypeError):
        logger.warning(f"Could not parse duration from ffprobe for: {video_path}")
        duration = 0.0
    except FileNotFoundError:
        logger.error("ffprobe not found. Please install ffmpeg.")
        duration = 0.0
    except subprocess.TimeoutExpired:
        logger.error(f"ffprobe timed out for: {video_path}")
        duration = 0.0

    # 2. Transcribe audio with Whisper (using cached model)
    transcript = ""
    model = _get_whisper_model()
    if model is not None:
        try:
            transcript_result = model.transcribe(str(video_path))
            transcript = transcript_result.get("text", "").strip()
        except Exception as e:
            logger.error(f"Whisper transcription failed: {e}")
            transcript = ""

    # 3. Words per minute
    words = len(transcript.split()) if transcript else 0
    wpm = round(words / (duration / 60), 2) if duration > 0 else None

    return {
        "speech_duration": duration,
        "transcript": transcript,
        "words_per_minute": wpm,
        "pauses": 0  # placeholder for silence detection
    }

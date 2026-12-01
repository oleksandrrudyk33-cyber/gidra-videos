"""Спільне завантаження faster-whisper (medium, int8, CPU) і розпізнавання одного файлу."""
import subprocess
import numpy as np

_M = None
VOW = "аеєиіїоуюяАЕЄИІЇОУЮЯ"


def model():
    global _M
    if _M is None:
        from faster_whisper import WhisperModel
        _M = WhisperModel("medium", device="cpu", compute_type="int8")
    return _M


def load16k(f):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                       capture_output=True, check=True).stdout
    return np.frombuffer(r, np.float32)


def transcribe(f):
    segs, _ = model().transcribe(load16k(f), language="uk", beam_size=5, condition_on_previous_text=False)
    return " ".join(s.text.strip() for s in segs).strip()


def syllables(text):
    return sum(c in VOW for c in text)


def speech_rate(text, f):
    """складів за секунду активного мовлення (без пауз)"""
    x = load16k(f)
    hop = 160
    n = len(x) // hop
    r = np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1))
    act = (r > max(0.006, np.percentile(r, 95) * 0.08)).sum() * hop / 16000
    return syllables(text) / max(act, 0.3)

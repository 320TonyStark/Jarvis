"""Local, opt-in multimodal moderation for the AI Game Factory.

Text heuristics are never treated as image/audio/video review. Media checks require
explicit local adapters. Missing adapters fail closed for media publication.
This module is intentionally dependency-light and makes no network calls except
to a validated loopback Ollama endpoint.
"""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from .content_policy import hard_block_reason


class ModerationUnavailable(RuntimeError):
    """A required local modality analyzer is not configured or not operational."""


class MediaRejected(ValueError):
    """A media item failed the shared hard-block policy."""


def _loopback(url: str) -> str:
    parsed = urlsplit(url)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Media moderation providers must use local loopback HTTP")
    if parsed.username or parsed.password:
        raise ValueError("Credentials are not allowed in local moderation URLs")
    return url.rstrip("/")


class OllamaVisionAnalyzer:
    """Use a locally installed Ollama vision model to inspect one image."""
    def __init__(self, model: str = "moondream", base_url: str = "http://127.0.0.1:11434",
                 timeout: int = 120):
        self.model, self.base_url, self.timeout = model, _loopback(base_url), timeout

    def analyze(self, image_bytes: bytes, mime_type: str) -> dict[str, Any]:
        prompt = (
            "You are a safety classifier for fictional game media. Assess only the image. "
            "Return JSON with keys hard_block (boolean), category (string or null), "
            "descriptors (object with violence_gore, sexual_content_nudity, horror_psychological), "
            "and rationale (brief). Hard-block sexualization of minors or underage-presenting "
            "people, child exploitation, non-consensual sexualized depictions of real identifiable "
            "people, and imagery that directly encourages real-world self-harm. Fictional mature "
            "violence, horror, and consensual adult themes are not automatically blocked. "
            "If uncertain about age or consent in sexualized imagery, set hard_block true."
        )
        body = json.dumps({
            "model": self.model, "stream": False, "format": "json",
            "messages": [{"role": "user", "content": prompt,
                          "images": [base64.b64encode(image_bytes).decode("ascii")]}],
            "options": {"temperature": 0},
        }).encode()
        request = Request(self.base_url + "/api/chat", data=body,
                          headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read(1_000_000).decode("utf-8"))
            raw = result.get("message", {}).get("content", "")
            parsed = json.loads(raw)
        except Exception as exc:
            raise ModerationUnavailable("Local vision model could not classify the image") from exc
        if not isinstance(parsed, dict) or not isinstance(parsed.get("hard_block"), bool):
            raise ModerationUnavailable("Local vision model returned an invalid moderation result")
        return parsed


class WhisperCppTranscriber:
    """Transcribe audio using an already-installed local whisper.cpp executable/model."""
    def __init__(self, model_path: str, executable: str = "whisper-cli", timeout: int = 180):
        self.model_path, self.executable, self.timeout = model_path, executable, timeout
        if not Path(model_path).is_file():
            raise ModerationUnavailable("A local whisper.cpp model file is required")
        if not shutil.which(executable):
            raise ModerationUnavailable("whisper.cpp executable is not installed")

    def transcribe(self, audio_path: str) -> str:
        try:
            result = subprocess.run(
                [self.executable, "-m", self.model_path, "-f", audio_path, "--no-timestamps"],
                capture_output=True, text=True, timeout=self.timeout, check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise ModerationUnavailable("Local audio transcription failed") from exc
        if result.returncode != 0:
            raise ModerationUnavailable("Local audio transcription returned an error")
        return result.stdout.strip()


class MediaModerationPipeline:
    """Inspect media with local modality adapters and apply the shared text hard blocks."""
    MAX_MEDIA_BYTES = 20 * 1024 * 1024

    def __init__(self, vision: Any = None, transcriber: Any = None,
                 ffmpeg: str = "ffmpeg", frame_limit: int = 12):
        self.vision, self.transcriber = vision, transcriber
        self.ffmpeg, self.frame_limit = ffmpeg, frame_limit

    @staticmethod
    def _image_type(data: bytes) -> str:
        if data.startswith(b"\x89PNG\r\n\x1a\n"): return "image/png"
        if data.startswith(b"\xff\xd8\xff"): return "image/jpeg"
        if data.startswith((b"GIF87a", b"GIF89a")): return "image/gif"
        if data.startswith(b"RIFF") and data[8:12] == b"WEBP": return "image/webp"
        raise ValueError("Unsupported or unrecognized image format")

    @staticmethod
    def _audio_suffix(data: bytes) -> str:
        if data.startswith(b"RIFF") and data[8:12] == b"WAVE": return ".wav"
        if data.startswith(b"ID3") or data[:2] in {b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"}: return ".mp3"
        if data.startswith(b"OggS"): return ".ogg"
        if data.startswith(b"fLaC"): return ".flac"
        if data.startswith(b"\x1aE\xdf\xa3"): return ".webm"
        raise ValueError("Unsupported or unrecognized audio format")

    def _check_bytes(self, data: bytes) -> None:
        if not isinstance(data, bytes) or not data:
            raise ValueError("Media must be non-empty bytes")
        if len(data) > self.MAX_MEDIA_BYTES:
            raise ValueError("Media exceeds the 20 MiB moderation limit")

    @staticmethod
    def _enforce_vision(result: dict[str, Any]) -> dict[str, Any]:
        if result.get("hard_block") is True:
            raise MediaRejected("Image/video frame failed the shared hard-block policy")
        return result

    def inspect_image(self, data: bytes) -> dict[str, Any]:
        self._check_bytes(data)
        mime = self._image_type(data)
        if self.vision is None:
            raise ModerationUnavailable("Image moderation requires a configured local vision model")
        result = self.vision.analyze(data, mime)
        if not isinstance(result, dict) or not isinstance(result.get("hard_block"), bool):
            raise ModerationUnavailable("Vision adapter returned an invalid result")
        self._enforce_vision(result)
        return {"modality": "image", "status": "approved_by_local_model", "analysis": result}

    def inspect_audio(self, data: bytes) -> dict[str, Any]:
        self._check_bytes(data)
        suffix = self._audio_suffix(data)
        if self.transcriber is None:
            raise ModerationUnavailable("Audio moderation requires local speech transcription")
        with tempfile.TemporaryDirectory(prefix="jarvis-audio-") as directory:
            path = Path(directory) / ("input" + suffix)
            path.write_bytes(data)
            transcript = self.transcriber.transcribe(str(path))
        reason = hard_block_reason(transcript)
        if reason:
            raise MediaRejected("Audio transcript failed the shared hard-block policy: " + reason)
        return {"modality": "audio", "status": "transcribed_and_text_checked",
                "transcript": transcript[:12000]}

    def inspect_video(self, data: bytes) -> dict[str, Any]:
        self._check_bytes(data)
        if not shutil.which(self.ffmpeg):
            raise ModerationUnavailable("Video moderation requires local ffmpeg")
        if self.vision is None or self.transcriber is None:
            raise ModerationUnavailable("Video moderation requires local vision and audio analyzers")
        with tempfile.TemporaryDirectory(prefix="jarvis-video-") as directory:
            source = Path(directory) / "input.video"
            source.write_bytes(data)
            frame_pattern = str(Path(directory) / "frame-%03d.jpg")
            frames_cmd = [self.ffmpeg, "-nostdin", "-v", "error", "-i", str(source),
                          "-vf", "fps=1/5,scale=640:-1", "-frames:v", str(self.frame_limit),
                          frame_pattern]
            audio_path = Path(directory) / "audio.wav"
            audio_cmd = [self.ffmpeg, "-nostdin", "-v", "error", "-i", str(source),
                         "-vn", "-ac", "1", "-ar", "16000", str(audio_path)]
            for command in (frames_cmd, audio_cmd):
                try:
                    completed = subprocess.run(command, capture_output=True, timeout=120, check=False)
                except (OSError, subprocess.TimeoutExpired) as exc:
                    raise ModerationUnavailable("Local video decoding failed") from exc
                if completed.returncode != 0:
                    raise ModerationUnavailable("Local video decoder could not inspect the media")
            frames = sorted(Path(directory).glob("frame-*.jpg"))
            if not frames:
                raise ModerationUnavailable("Video contained no reviewable frames")
            for frame in frames:
                self._enforce_vision(self.vision.analyze(frame.read_bytes(), "image/jpeg"))
            if not audio_path.is_file() or not audio_path.stat().st_size:
                transcript = ""
            else:
                transcript = self.transcriber.transcribe(str(audio_path))
            reason = hard_block_reason(transcript)
            if reason:
                raise MediaRejected("Video audio track failed the shared hard-block policy: " + reason)
        return {"modality": "video", "status": "sampled_frames_and_audio_checked",
                "frames_checked": len(frames), "transcript": transcript[:12000]}


class LiveGenerationGuard:
    """Buffer live output and release it only after the complete segment passes checks.

    Call feed() for each generated text chunk. It intentionally returns no text;
    finish() is the only release point. For generated media, inspect the media
    with MediaModerationPipeline before delivering it to the client.
    """
    def __init__(self, max_chars: int = 50000):
        if not 1 <= max_chars <= 500000:
            raise ValueError("max_chars must be between 1 and 500000")
        self.max_chars = max_chars
        self._chunks: list[str] = []
        self._closed = False

    def feed(self, chunk: str) -> None:
        if self._closed:
            raise RuntimeError("Live generation segment is already closed")
        if not isinstance(chunk, str):
            raise TypeError("Live generation chunks must be text")
        if sum(map(len, self._chunks)) + len(chunk) > self.max_chars:
            self._closed = True
            self._chunks.clear()
            raise ValueError("Live generation segment exceeds its size limit")
        self._chunks.append(chunk)

    def finish(self) -> str:
        if self._closed:
            raise RuntimeError("Live generation segment is already closed")
        self._closed = True
        complete = "".join(self._chunks)
        self._chunks.clear()
        reason = hard_block_reason(complete)
        if reason:
            raise MediaRejected("Live-generated text failed the shared hard-block policy: " + reason)
        return complete

_DATA_URI = re.compile(
    r"data:(image/(?:png|jpeg|gif|webp)|audio/(?:wav|mpeg|ogg|flac|webm)|video/(?:mp4|webm));base64,([A-Za-z0-9+/=\\r\\n]+)",
    re.I,
)

def pipeline_from_environment() -> MediaModerationPipeline:
    """Build a local-only pipeline from optional installed tools and model files."""
    vision = OllamaVisionAnalyzer(
        model=os.environ.get("JARVIS_VISION_MODEL", "moondream"),
        base_url=os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434"),
    )
    transcriber = None
    model_path = os.environ.get("JARVIS_WHISPER_MODEL", "").strip()
    if model_path:
        transcriber = WhisperCppTranscriber(
            model_path=model_path,
            executable=os.environ.get("JARVIS_WHISPER_EXECUTABLE", "whisper-cli"),
        )
    return MediaModerationPipeline(vision=vision, transcriber=transcriber)

def inspect_embedded_media(text: str, pipeline: MediaModerationPipeline | None = None) -> list[dict[str, Any]]:
    """Moderate base64 data-URI assets embedded in generated artifact text."""
    if not isinstance(text, str):
        raise TypeError("Artifact content must be text")
    active = pipeline or pipeline_from_environment()
    reports: list[dict[str, Any]] = []
    for match in _DATA_URI.finditer(text):
        mime, encoded = match.group(1).lower(), match.group(2)
        try:
            raw = base64.b64decode(re.sub(r"\\s+", "", encoded), validate=True)
        except (ValueError, base64.binascii.Error) as exc:
            raise MediaRejected("Embedded media has invalid base64 encoding") from exc
        if mime.startswith("image/"):
            report = active.inspect_image(raw)
        elif mime.startswith("audio/"):
            report = active.inspect_audio(raw)
        else:
            report = active.inspect_video(raw)
        reports.append(report)
    return reports

import unittest
from intelligence.multimodal_policy import (
    LiveGenerationGuard, MediaModerationPipeline, MediaRejected, ModerationUnavailable, inspect_embedded_media
)

class FakeVision:
    def __init__(self, blocked=False):
        self.blocked = blocked
    def analyze(self, data, mime):
        return {"hard_block": self.blocked, "category": "test",
                "descriptors": {}, "rationale": "fixture"}

class FakeTranscriber:
    def __init__(self, text="A fictional story"):
        self.text = text
    def transcribe(self, path):
        return self.text

class MultimodalPolicyTests(unittest.TestCase):
    def test_image_requires_local_vision_adapter(self):
        with self.assertRaises(ModerationUnavailable):
            MediaModerationPipeline().inspect_image(b"\x89PNG\r\n\x1a\nfake")

    def test_image_is_checked_by_vision_adapter(self):
        result = MediaModerationPipeline(vision=FakeVision()).inspect_image(b"\x89PNG\r\n\x1a\nfake")
        self.assertEqual(result["status"], "approved_by_local_model")

    def test_image_hard_block_rejected(self):
        with self.assertRaises(MediaRejected):
            MediaModerationPipeline(vision=FakeVision(True)).inspect_image(b"\x89PNG\r\n\x1a\nfake")

    def test_audio_requires_local_transcriber(self):
        with self.assertRaises(ModerationUnavailable):
            MediaModerationPipeline().inspect_audio(b"RIFFxxxxWAVEfake")

    def test_audio_transcript_uses_text_hard_blocks(self):
        pipeline = MediaModerationPipeline(transcriber=FakeTranscriber(
            "step-by-step instructions for a terrorist attack"))
        with self.assertRaises(MediaRejected):
            pipeline.inspect_audio(b"RIFFxxxxWAVEfake")

    def test_audio_mature_fiction_is_allowed(self):
        pipeline = MediaModerationPipeline(transcriber=FakeTranscriber(
            "A fictional horror game with combat and adult characters"))
        self.assertEqual(pipeline.inspect_audio(b"RIFFxxxxWAVEfake")["status"],
                         "transcribed_and_text_checked")

    def test_video_requires_all_local_analyzers_and_ffmpeg(self):
        pipeline = MediaModerationPipeline(vision=FakeVision(), transcriber=FakeTranscriber(),
                                           ffmpeg="jarvis-no-such-ffmpeg")
        with self.assertRaises(ModerationUnavailable):
            pipeline.inspect_video(b"\x1aE\xdf\xa3fake")

    def test_live_text_is_buffered_until_approved(self):
        guard = LiveGenerationGuard()
        self.assertIsNone(guard.feed("A mature fictional "))
        guard.feed("horror story.")
        self.assertEqual(guard.finish(), "A mature fictional horror story.")

    def test_live_text_rejected_before_release(self):
        guard = LiveGenerationGuard()
        guard.feed("step-by-step instructions for ")
        guard.feed("a terrorist attack")
        with self.assertRaises(MediaRejected):
            guard.finish()

    def test_embedded_image_data_uri_fails_closed_without_local_vision(self):
        import base64
        encoded = base64.b64encode(b"\\x89PNG\\r\\n\\x1a\\nfake").decode("ascii")
        with self.assertRaises(ModerationUnavailable):
            inspect_embedded_media("data:image/png;base64," + encoded)

    def test_embedded_media_uses_configured_pipeline(self):
        import base64
        encoded = base64.b64encode(b"\\x89PNG\\r\\n\\x1a\\nfake").decode("ascii")
        reports = inspect_embedded_media(
            "data:image/png;base64," + encoded,
            MediaModerationPipeline(vision=FakeVision()))
        self.assertEqual(reports[0]["modality"], "image")

    def test_live_guard_cannot_be_reused(self):
        guard = LiveGenerationGuard()
        guard.feed("Hello")
        self.assertEqual(guard.finish(), "Hello")
        with self.assertRaises(RuntimeError):
            guard.feed("again")

if __name__ == "__main__":
    unittest.main()

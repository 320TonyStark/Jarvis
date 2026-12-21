import json
import unittest
from unittest.mock import patch

from intelligence.providers import (
    MAX_PROVIDER_RESPONSE_BYTES,
    OllamaProvider,
    ProviderError,
)


class FakeResponse:
    def __init__(self, body):
        self.body = body
        self.read_size = None

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, size=-1):
        self.read_size = size
        return self.body[:size] if size >= 0 else self.body


class OllamaProviderTests(unittest.TestCase):
    def setUp(self):
        self.provider = OllamaProvider(
            "http://127.0.0.1:11434", "test-model", timeout=5
        )

    def test_response_is_read_with_a_strict_size_bound(self):
        body = json.dumps({"message": {"content": "local response"}}).encode()
        response = FakeResponse(body)
        with patch("intelligence.providers.urlopen", return_value=response):
            self.assertEqual(self.provider.generate("test prompt"), "local response")
        self.assertEqual(response.read_size, MAX_PROVIDER_RESPONSE_BYTES + 1)

    def test_oversized_response_is_rejected_before_json_parsing(self):
        response = FakeResponse(b"x" * 33)
        with patch("intelligence.providers.MAX_PROVIDER_RESPONSE_BYTES", 32):
            with patch("intelligence.providers.urlopen", return_value=response):
                with self.assertRaisesRegex(ProviderError, "response exceeded 32 bytes"):
                    self.provider.generate("test prompt")
        self.assertEqual(response.read_size, 33)

    def test_invalid_json_is_reported_as_provider_error(self):
        response = FakeResponse(b"not-json")
        with patch("intelligence.providers.urlopen", return_value=response):
            with self.assertRaisesRegex(ProviderError, "invalid response"):
                self.provider.generate("test prompt")


if __name__ == "__main__":
    unittest.main()

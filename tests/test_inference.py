import io
import tempfile
import threading
import unittest
from http.server import HTTPServer
from pathlib import Path

from app.inference import generate, save_response, stream_events
from app.settings import Settings
from fake_inference_handler import FakeInferenceHandler


class InferenceTests(unittest.TestCase):
    def test_stream_parser(self):
        response = io.BytesIO(b': keepalive\n\ndata: {"choices": []}\n\ndata: [DONE]\n')
        self.assertEqual(list(stream_events(response)), [{"choices": []}])

    def test_truncated_stream(self):
        with self.assertRaisesRegex(RuntimeError, "completion sentinel"):
            list(stream_events(io.BytesIO(b'data: {"choices": []}\n')))

    def test_stream_rejects_non_object_json(self):
        with self.assertRaisesRegex(ValueError, "Expected a JSON object"):
            list(stream_events(io.BytesIO(b"data: []\n\ndata: [DONE]\n")))

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "result.txt"
            save_response(path, "first")
            with self.assertRaises(FileExistsError):
                save_response(path, "second")

            self.assertEqual(path.read_text(encoding="utf-8"), "first")
            self.assertEqual(list(Path(temporary).iterdir()), [path])

    def test_client_with_mock_server(self):
        with HTTPServer(("127.0.0.1", 0), FakeInferenceHandler) as server, tempfile.TemporaryDirectory() as temporary:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                settings = Settings(port=server.server_port)
                path = Path(temporary) / "response.txt"
                generate(settings, "Write C++", path)
                self.assertEqual(path.read_text(encoding="utf-8"), "int main() {}")
                with self.assertRaisesRegex(RuntimeError, "Local HTTP 302"):
                    generate(settings, "redirect")
            finally:
                server.shutdown()
                thread.join()

    def test_empty_prompt(self):
        with self.assertRaisesRegex(ValueError, "Prompt cannot be empty"):
            generate(Settings(), "  ")

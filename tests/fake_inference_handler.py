import json
from http.server import BaseHTTPRequestHandler


class FakeInferenceHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/health":
            self.send_error(404)
            return

        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"status":"ok"}')

    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/completion":
            if payload.get("n_predict") != 128 or payload.get("cache_prompt") is not False or payload.get("stream") is not True:
                self.send_error(400)
                return

            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'data: {"content":"test","tokens":[1],"stop":false}\n\n')
            self.wfile.write(b'data: {"stop":true,"timings":{"predicted_n":128,"predicted_per_second":50.0,"prompt_per_second":300.0},"truncated":false}\n\n')
            return

        if payload["model"] not in ("qwen4", "qwen-coder"):
            self.send_error(400)
            return

        if payload["messages"][-1]["content"] == "redirect":
            self.send_response(302)
            self.send_header("Location", "https://example.com/")
            self.end_headers()
            return

        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'data: {"choices":[{"delta":{"content":"int main() {}"}}]}\n\n')
        self.wfile.write(b'data: {"choices":[{"finish_reason":"stop","delta":{}}],"usage":{"completion_tokens":5}}\n\ndata: [DONE]\n\n')

    def log_message(self, format, *args):
        pass

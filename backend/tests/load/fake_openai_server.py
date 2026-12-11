#!/usr/bin/env python3
"""Loopback-only OpenAI-compatible fake for QA-19 tutor load authoring.

No provider credentials, external network calls, prompt persistence or PII.
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        if self.path != "/v1/chat/completions":
            self.send_error(404)
            return
        if self.headers.get("Authorization") != "Bearer qa-local-fake":
            self.send_error(401)
            return
        length = int(self.headers.get("Content-Length", "0"))
        if length < 1 or length > 256_000:
            self.send_error(413)
            return
        # Parse to reject malformed input, but never log or persist the prompt.
        try:
            json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_error(400)
            return
        body = json.dumps({
            "id": "chatcmpl-whetzy-qa-synthetic",
            "object": "chat.completion",
            "created": 0,
            "model": "whetzy-qa-fake",
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": "Synthetic explanation from the local QA provider."},
                "finish_reason": "stop",
            }],
            "usage": {
                "prompt_tokens": 128,
                "completion_tokens": 32,
                "total_tokens": 160,
            },
        }).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, _format: str, *_args: object) -> None:
        # Never log request bodies, authorization headers or prompt material.
        return


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8001), Handler)
    print("Synthetic tutor provider listening only on http://127.0.0.1:8001/v1")
    server.serve_forever()

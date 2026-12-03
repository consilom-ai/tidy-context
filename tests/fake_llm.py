"""A tiny fake OpenAI-compatible chat endpoint for offline adapter tests (127.0.0.1 only, standard library).

    python3 tests/fake_llm.py --port 18765 --log requests.jsonl --handover /path/to/handover.md [--prompt-tokens 150000]

Behaviour (deterministic, no model):
- Every request body is appended to the log file (one JSON line) so a test can inspect what Hermes sent.
- If the conversation contains the tidy-context offer marker and no tool result is present yet: the reply is a
  call to tidy_context_finish for --handover, directly or (Hermes Tool Search) through the tool_call bridge.
- If the last message is a tool result: the reply is the text "FINISHED: <tool result>".
- Otherwise: the reply is "ok".
The usage block reports --prompt-tokens as the prompt size, so the adapter sees a large chat.
"""

import argparse
import json
import sys
import time
from typing import Any
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MARKER = "[tidy-context]"


def flatten(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(p.get("text", "") for p in content if isinstance(p, dict))
    return ""


class Handler(BaseHTTPRequestHandler):
    args: Any = None

    def log_message(self, format, *a):  # noqa: A002  # quiet
        pass

    def _send_json(self, code, payload):
        data = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.rstrip("/").endswith("/models"):
            self._send_json(200, {"object": "list", "data": [{"id": "fake-model", "object": "model"}]})
        else:
            self._send_json(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length) or b"{}")
        with open(self.args.log, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"path": self.path, "body": body}) + "\n")
        if not self.path.endswith("/chat/completions"):
            return self._send_json(404, {"error": "not found"})
        messages = body.get("messages") or []
        tools = {t.get("function", {}).get("name") for t in body.get("tools") or []}
        offered = any(MARKER in flatten(m.get("content")) for m in messages if m.get("role") in ("user", "system"))
        has_tool_result = any(m.get("role") == "tool" for m in messages)
        message = {"role": "assistant", "content": "ok"}
        finish = "stop"
        if has_tool_result:
            last = [m for m in messages if m.get("role") == "tool"][-1]
            message["content"] = "FINISHED: " + flatten(last.get("content"))[:600]
        elif offered and self.args.handover and ("tidy_context_finish" in tools or "tool_call" in tools):
            arguments = {"file_path": self.args.handover, "topic": "Fake topic",
                         "opening_summary": "Fake summary of the work so far."}
            if "tidy_context_finish" in tools:  # direct tool
                name, call_args = "tidy_context_finish", arguments
            else:  # Hermes Tool Search bridge: deferred plugin tools go through tool_call
                name, call_args = "tool_call", {"calls": [{"name": "tidy_context_finish", "arguments": arguments}]}
            message = {"role": "assistant", "content": None, "tool_calls": [{
                "id": "call_1", "type": "function", "function": {"name": name, "arguments": json.dumps(call_args)}}]}
            finish = "tool_calls"
        usage = {"prompt_tokens": self.args.prompt_tokens, "completion_tokens": 20, "total_tokens": self.args.prompt_tokens + 20}
        base = {"id": "chatcmpl-fake", "object": "chat.completion", "created": int(time.time()), "model": "fake-model"}
        if body.get("stream"):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            delta = dict(message)
            if "tool_calls" in delta:
                delta["tool_calls"] = [dict(tc, index=0) for tc in delta["tool_calls"]]
            chunks = [
                dict(base, object="chat.completion.chunk", choices=[{"index": 0, "delta": delta, "finish_reason": None}]),
                dict(base, object="chat.completion.chunk", choices=[{"index": 0, "delta": {}, "finish_reason": finish}], usage=usage),
            ]
            for chunk in chunks:
                self.wfile.write(("data: " + json.dumps(chunk) + "\n\n").encode())
            self.wfile.write(b"data: [DONE]\n\n")
            return
        self._send_json(200, dict(base, choices=[{"index": 0, "message": message, "finish_reason": finish}], usage=usage))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=18765)
    parser.add_argument("--log", required=True)
    parser.add_argument("--handover", default="")
    parser.add_argument("--prompt-tokens", type=int, default=150000)
    Handler.args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", Handler.args.port), Handler)
    print("fake llm on 127.0.0.1:%d" % Handler.args.port, flush=True)
    server.serve_forever()


if __name__ == "__main__":
    sys.exit(main())

"""DeepSeek adapter: makes our Cloudflare Worker look like a standard OpenAI-compatible API.

Coding agents (OpenCode, Aider, OpenHands) speak the OpenAI "chat completions" format. Our Worker is almost the
same, with three differences that this adapter hides:
  1. login header:  agents send "Authorization: Bearer ...", the Worker wants "X-Worker-Key: ..."
  2. answer shape:  the Worker wraps the answer in {"model": ..., "result": {...}}; agents expect just {...}
  3. streaming:     agents ask for a word-by-word stream; the Worker always answers in one piece, so the adapter
                    replays the full answer as a short stream (same content, just in the stream format)
It also retries the Worker's temporary errors (4002 "could not route", 429, 5xx) and keeps max_tokens within the
Worker's limit (about 8,000 output tokens).

Local use only (Docker network). No third-party packages. Settings (environment):
  WORKER_URL, WORKER_KEY   our Worker (from .env: CLOUDFLARE_WORKER_URL / CLOUDFLARE_WORKER_KEY)
  PORT                     default 8090
  LOG_FILE                 optional: one JSON line per call (tokens, time), for the cost/score sheet
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

WORKER_URL = os.environ["WORKER_URL"].rstrip("/")
WORKER_KEY = os.environ["WORKER_KEY"]
PORT = int(os.environ.get("PORT", "8090"))
LOG_FILE = os.environ.get("LOG_FILE", "")
MAX_OUTPUT_TOKENS = 8000
RETRY_WAITS = (3, 8, 20)
MODEL_ID = "deepseek-v4.1-flash"


def call_worker(body: dict) -> dict:
    data = json.dumps(body).encode("utf-8")
    for attempt in range(len(RETRY_WAITS) + 1):
        req = urllib.request.Request(WORKER_URL, data=data, method="POST", headers={
            "Content-Type": "application/json", "X-Worker-Key": WORKER_KEY,
            "User-Agent": "starwall-deepseek-adapter/1.0"})  # Cloudflare blocks default Python user agents
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                return json.loads(resp.read())["result"]
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:500]
            temporary = e.code == 429 or e.code >= 500 or "4002" in detail
            if temporary and attempt < len(RETRY_WAITS):
                print(f"worker {e.code}, retrying: {detail[:150]}", file=sys.stderr, flush=True)
                time.sleep(RETRY_WAITS[attempt])
                continue
            raise RuntimeError(f"Worker returned {e.code}: {detail}") from None
        except urllib.error.URLError as e:
            if attempt < len(RETRY_WAITS):
                time.sleep(RETRY_WAITS[attempt])
                continue
            raise RuntimeError(f"Worker unreachable: {e.reason}") from None


def clean_request(body: dict) -> dict:
    """What the Worker accepts: the OpenAI request without streaming options, output within the limit."""
    out = {k: v for k, v in body.items() if k not in ("stream", "stream_options", "model", "user", "store")}
    limit = out.pop("max_completion_tokens", None) or out.get("max_tokens") or MAX_OUTPUT_TOKENS
    out["max_tokens"] = min(int(limit), MAX_OUTPUT_TOKENS)
    out.setdefault("reasoning_effort", "low")
    # DeepSeek's thinking text is not needed in the history and only makes every call bigger
    for m in out.get("messages") or []:
        if isinstance(m, dict):
            m.pop("reasoning_content", None)
    return out


def stream_events(result: dict):
    """Replay a complete answer as OpenAI stream chunks (server-sent events)."""
    choice = (result.get("choices") or [{}])[0]
    msg = choice.get("message") or {}
    base = {"id": result.get("id", "chatcmpl-adapter"), "object": "chat.completion.chunk",
            "created": result.get("created", int(time.time())), "model": MODEL_ID}

    def chunk(delta, finish=None, usage=None):
        c = {**base, "choices": [{"index": 0, "delta": delta, "finish_reason": finish}]}
        if usage is not None:
            c["usage"] = usage
        return f"data: {json.dumps(c)}\n\n".encode("utf-8")

    yield chunk({"role": "assistant", "content": ""})
    if msg.get("content"):
        yield chunk({"content": msg["content"]})
    for i, tc in enumerate(msg.get("tool_calls") or []):
        fn = tc.get("function") or {}
        yield chunk({"tool_calls": [{"index": i, "id": tc.get("id") or f"call_{i}", "type": "function",
                                     "function": {"name": fn.get("name", ""), "arguments": fn.get("arguments") or "{}"}}]})
    finish = choice.get("finish_reason") or ("tool_calls" if msg.get("tool_calls") else "stop")
    yield chunk({}, finish)
    usage = result.get("usage") or {}
    yield f"data: {json.dumps({**base, 'choices': [], 'usage': {k: usage.get(k, 0) for k in ('prompt_tokens', 'completion_tokens', 'total_tokens')}})}\n\n".encode()
    yield b"data: [DONE]\n\n"


def log_call(result: dict, seconds: float, stream: bool):
    if not LOG_FILE:
        return
    u = result.get("usage") or {}
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "seconds": round(seconds, 1),
                            "prompt_tokens": u.get("prompt_tokens", 0), "completion_tokens": u.get("completion_tokens", 0),
                            "stream": stream}) + "\n")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _json(self, status, obj):
        data = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.rstrip("/").endswith("/models"):
            return self._json(200, {"object": "list", "data": [{"id": MODEL_ID, "object": "model", "owned_by": "starwall"}]})
        if self.path.rstrip("/") in ("", "/health"):
            return self._json(200, {"status": "ok", "model": MODEL_ID})
        self._json(404, {"error": {"message": "not found"}})

    def do_POST(self):
        if not self.path.rstrip("/").endswith("/chat/completions"):
            return self._json(404, {"error": {"message": "only /v1/chat/completions is supported"}})
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except ValueError:
            return self._json(400, {"error": {"message": "body must be JSON"}})
        stream = bool(body.get("stream"))
        t0 = time.time()
        try:
            result = call_worker(clean_request(body))
        except Exception as e:  # noqa: BLE001 - tell the agent what went wrong instead of hanging
            print(f"error: {e}", file=sys.stderr, flush=True)
            return self._json(502, {"error": {"message": str(e), "type": "upstream_error"}})
        log_call(result, time.time() - t0, stream)
        for ch in result.get("choices") or []:
            (ch.get("message") or {}).pop("reasoning_content", None)
        result["model"] = MODEL_ID
        if not stream:
            return self._json(200, result)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        for part in stream_events(result):
            self.wfile.write(part)
            self.wfile.flush()
        self.close_connection = True

    def log_message(self, fmt, *args):
        print(f"{self.address_string()} {fmt % args}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    print(f"DeepSeek adapter on :{PORT} -> Worker", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()

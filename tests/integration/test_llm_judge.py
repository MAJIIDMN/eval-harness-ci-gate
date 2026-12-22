"""The LLM judges run against a stub OpenAI-compatible server on 127.0.0.1, so the wiring and the
verdict cache are tested without a key or network. The stub's verdicts say nothing about quality."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from evalkit.config import load_config
from evalkit.runner import run_eval

from tests.conftest import smoke_rows


class Stub(BaseHTTPRequestHandler):
    calls: list[str] = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        prompt = body["messages"][0]["content"]
        Stub.calls.append(prompt)
        verdict = {"score": 5 if "Rubric (faithfulness)" in prompt else 4, "reason": "stub"}
        reply = {
            "choices": [{"message": {"content": json.dumps(verdict)}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 10},
        }
        data = json.dumps(reply).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


@pytest.fixture
def stub_url():
    server = None
    for port in range(18760, 18780):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), Stub)
            break
        except OSError:
            continue
    assert server is not None, "no free port in 18760-18779"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}/v1"
    server.shutdown()
    server.server_close()


def test_rubric_judges_grade_every_answer_once_then_replay_from_cache(stub_url, tmp_path):
    cfg = load_config(
        "configs/rag_llm.yaml",
        {"dataset": {"split": "smoke"}, "cache": {"path": str(tmp_path / "cache")}},
    )
    cfg.judges = [j.model_copy(update={"base_url": stub_url}) for j in cfg.judges]

    Stub.calls.clear()
    run = run_eval(cfg)
    assert len(Stub.calls) == 2 * smoke_rows()
    assert run.metrics["judge_llm_correctness"].mean == pytest.approx(0.75)
    assert run.metrics["judge_llm_faithfulness"].mean == 1.0
    assert "judge_correctness" in run.metrics  # the offline judge still runs
    faithfulness_prompts = [p for p in Stub.calls if "Rubric (faithfulness)" in p]
    assert any('"passages"' in p for p in faithfulness_prompts)

    Stub.calls.clear()
    run_eval(cfg)
    assert Stub.calls == []

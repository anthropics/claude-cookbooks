"""Run the webhook block of CMA_operate_in_production.ipynb against a fake API.

The block is markdown, so executing the notebook does not cover it. Its
dependencies are not installed by the cookbook:

    uv run --with fastapi --with "anthropic[webhooks]>=2.25.0" \
        pytest tests/test_operate_webhook_block.py
"""

from __future__ import annotations

import base64
import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
standardwebhooks = pytest.importorskip("standardwebhooks")
httpx2 = pytest.importorskip("httpx2")

from anthropic import Anthropic, DefaultHttpxClient  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

NOTEBOOK = Path(__file__).parents[1] / "managed_agents" / "CMA_operate_in_production.ipynb"
# Fake keys, built here so that secret scanners do not report them.
KEY = "whsec_" + base64.b64encode(b"a" * 32).decode()
WRONG_KEY = "whsec_" + base64.b64encode(b"b" * 32).decode()
SESSION = "sesn_1"
NOW = "2026-01-01T00:00:00Z"


def load_block() -> str:
    for cell in json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]:
        for block in re.findall(r"```python\n(.*?)```", "".join(cell["source"]), re.S):
            if "@app.post" in block:
                return block
    raise AssertionError("webhook block not found")


class Server:
    """The copied block, with a fake events API and recorders for the reader's functions."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, page_size: int = 20):
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
        monkeypatch.setenv("ANTHROPIC_WEBHOOK_SIGNING_KEY", KEY)
        self.page_size = page_size
        self.events: list[dict] = []
        self.calls: list[tuple] = []
        self.sent: list[dict] = []
        handled: set[str] = set()
        self.ns: dict = {"already_handled": handled.__contains__, "mark_handled": handled.add}
        for name in (
            "enqueue_for_review",
            "record_decision",
            "finalize_run",
            "review_budget",
            "page_an_operator",
        ):
            self.ns[name] = lambda *args, _name=name: self.calls.append((_name, *args[1:2]))
        exec(load_block(), self.ns)  # noqa: S102
        self.ns["client"] = Anthropic(
            http_client=DefaultHttpxClient(transport=httpx2.MockTransport(self._api))
        )
        self.http = TestClient(self.ns["app"], raise_server_exceptions=False)

    def _api(self, request):
        if request.method == "POST":
            self.sent += json.loads(request.content)["events"]
            return httpx2.Response(200, json={"data": []})
        query = request.url.params
        types = query.get_list("types[]") or query.get_list("types")
        found = [e for e in self.events if not types or e["type"] in types]
        if query.get("order") == "desc":
            found.reverse()
        start = int(query.get("page", 0))
        end = start + int(query.get("limit", self.page_size))
        next_page = str(end) if end < len(found) else None
        return httpx2.Response(200, json={"data": found[start:end], "next_page": next_page})

    def add(self, type_: str, **fields) -> str:
        event_id = f"sevt_{len(self.events)}"
        self.events.append({"id": event_id, "type": type_, "processed_at": NOW, **fields})
        return event_id

    def call_tool(self, name: str) -> str:
        return self.add("agent.custom_tool_use", name=name, input={"receipt_id": "r1"})

    def idle(self, reason: str, event_ids: list[str] | None = None) -> None:
        stop = {"type": reason} | ({"event_ids": event_ids} if event_ids is not None else {})
        self.add("session.status_idle", stop_reason=stop)

    def deliver(self, id_: str = "whe_1", type_: str = "session.status_idled", key: str = KEY):
        data = {
            "type": type_,
            "id": SESSION,
            "session_id": SESSION,
            "organization_id": "org",
            "workspace_id": "wrkspc",
        }
        body = json.dumps({"type": "event", "id": id_, "created_at": NOW, "data": data})
        now = datetime.now(UTC)
        headers = {
            "webhook-id": id_,
            "webhook-timestamp": str(int(now.timestamp())),
            "webhook-signature": standardwebhooks.Webhook(key).sign(id_, now, body),
        }
        return self.http.post("/webhooks/anthropic", content=body, headers=headers).status_code


@pytest.fixture
def server(monkeypatch):
    return Server(monkeypatch)


def test_bad_signature_is_refused(server):
    server.idle("end_turn")
    assert server.deliver(key=WRONG_KEY) == 401
    assert server.http.post("/webhooks/anthropic", content="{}").status_code == 401
    assert server.calls == []


@pytest.mark.parametrize("later_calls", [0, 1, 19, 20, 60])
def test_pending_escalation_is_queued_in_a_session_of_any_length(server, later_calls):
    for _ in range(30):
        server.add("agent.message", content=[])
    pending = server.call_tool("escalate")
    for _ in range(later_calls):
        server.call_tool("escalate")
    server.idle("requires_action", [pending])
    assert server.deliver() == 200
    assert server.calls == [("enqueue_for_review", pending)]


@pytest.mark.parametrize(
    ("reason", "expected"),
    [
        ("end_turn", [("finalize_run",)]),
        ("retries_exhausted", [("page_an_operator", "retries_exhausted")]),
        ("refusal", [("page_an_operator", "refusal")]),
        ("budget_reached", []),
    ],
)
def test_only_end_turn_finalizes(server, reason, expected):
    server.idle(reason)
    assert server.deliver() == 200
    assert server.calls == expected


def test_decide_is_recorded_and_answered(server):
    decide, escalate = server.call_tool("decide"), server.call_tool("escalate")
    server.idle("requires_action", [decide, escalate])
    assert server.deliver() == 200
    assert sorted(server.calls) == [("enqueue_for_review", escalate), ("record_decision", decide)]
    assert [e["custom_tool_use_id"] for e in server.sent] == [decide]


def test_unexpected_tool_call_goes_to_an_operator(server):
    server.idle("requires_action", [server.call_tool("something_else")])
    assert server.deliver() == 200
    assert [name for name, *_ in server.calls] == ["page_an_operator"]


def test_late_delivery_does_not_finalize_a_running_session(server):
    server.idle("end_turn")
    server.add("session.status_running")
    assert server.deliver() == 200
    assert server.calls == []


def test_repeated_delivery_is_ignored(server):
    server.idle("end_turn")
    assert [server.deliver(), server.deliver()] == [200, 200]
    assert server.calls == [("finalize_run",)]


@pytest.mark.parametrize("reason", ["end_turn", "retries_exhausted"])
def test_two_deliveries_act_once_on_the_same_idle(server, reason):
    decide = server.call_tool("decide")
    server.idle("requires_action", [decide])
    assert server.deliver("whe_1") == 200
    server.add("session.status_running")
    server.idle(reason)
    # whe_2 belongs to an earlier idle, but is handled after the session stopped.
    assert [server.deliver("whe_2"), server.deliver("whe_3")] == [200, 200]
    assert len(server.calls) == 2
    assert server.calls[0] == ("record_decision", decide)


def test_failed_delivery_is_handled_when_retried(server):
    server.idle("end_turn")
    finalize, failures = server.ns["finalize_run"], [RuntimeError("database down")]

    def fail_once(*args):
        if failures:
            raise failures.pop()
        finalize(*args)

    server.ns["finalize_run"] = fail_once
    assert [server.deliver(), server.deliver()] == [500, 200]
    assert server.calls == [("finalize_run",)]


def test_budget_event_and_human_decision(server):
    assert server.deliver(type_="session.budget_reached") == 200
    assert server.calls == [("review_budget",)]
    server.ns["submit_review"](SESSION, "sevt_1", "approve")
    assert json.loads(server.sent[0]["content"][0]["text"]) == {"human_decision": "approve"}

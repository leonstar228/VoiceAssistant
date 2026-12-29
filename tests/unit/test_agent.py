import json
from unittest.mock import patch

import httpx
import pytest

from ai.agent import Agent


CALL = {"type": "function_call", "name": "open_calculator", "arguments": {}, "id": "fn1"}
ANSWER = {"type": "model_output", "content": [{"type": "text", "text": "Готово!"}]}


@pytest.fixture
def agent():
    assistant = Agent("test-key")
    yield assistant
    assistant.client.close()


def test_function_call_roundtrip(agent, monkeypatch):
    """Використовує справжню серіалізацію SDK, підміняє лише HTTP-транспорт."""
    requests = []

    def send(client, request, **kwargs):
        requests.append(json.loads(request.content))
        steps = [CALL] if len(requests) == 1 else [ANSWER]
        return httpx.Response(200, json={"status": "completed", "steps": steps}, request=request)

    monkeypatch.setattr(httpx.Client, "send", send)
    with patch("tools.pcprocess.subprocess.Popen") as popen:
        reply = agent.respond("Мені потрібен калькулятор")
        popen.assert_called_once_with(["calc.exe"])
    assert reply.text == "Готово!"
    first, second = requests
    assert first["store"] is False
    assert len(first["tools"]) == 4
    assert second["input"][1] == CALL
    result = second["input"][2]
    assert result["type"] == "function_result"
    assert result["call_id"] == CALL["id"]
    assert json.loads(result["result"][0]["text"])["ok"]


def make_response(*steps):
    from google.genai.interactions import Interaction
    return Interaction(status="completed", steps=list(steps))


@pytest.mark.parametrize("calls", [
    [CALL, CALL], [dict(CALL, name="unknown")], [dict(CALL, arguments={"command": "foo"})],
])
def test_reject_unexpected_calls(agent, calls):
    with patch.object(agent, "_request", return_value=make_response(*calls)), \
            patch("ai.agent.execute") as execute:
        assert not agent.respond("запит").ok
        execute.assert_not_called()


def test_no_retry_after_launch(agent):
    with patch.object(agent, "_request", side_effect=[make_response(CALL), None]), \
            patch("tools.pcprocess.subprocess.Popen") as popen:
        reply = agent.respond("калькулятор")
        assert reply.ok and reply.notice
        popen.assert_called_once()


def test_api_failure_before_action(agent):
    with patch.object(agent, "_request", return_value=None):
        assert agent.respond("завершити роботу").stop


def test_text_only(agent):
    with patch.object(agent, "_request", return_value=make_response(ANSWER)), \
            patch("ai.agent.execute") as execute:
        assert agent.respond("Привіт").text == "Готово!"
        execute.assert_not_called()

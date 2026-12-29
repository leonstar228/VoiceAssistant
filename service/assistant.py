from collections.abc import Callable

from ai.agent import Agent
from service import speech
from service.commands import Reply


def run_turn(agent: Agent, command: str | None, voice: bool,
             notify: Callable[[str, str], None]) -> Reply:
    """Одна команда. Для голосового вводу передайте command=None."""
    if command is None:
        command = speech.listen(lambda message: notify("status", message))
    notify("command", command)
    notify("status", "Обробляю…")
    reply = agent.respond(command)
    notify("reply", reply.text)
    if reply.notice:
        notify("notice", reply.notice)
    if voice:
        notify("status", "Відповідаю…")
        try:
            speech.speak(reply.text)
        except speech.SpeechError as error:
            notify("notice", str(error))
    return reply

from collections.abc import Callable
from dataclasses import dataclass

from core.webprocess import open_youtube
from tools.pcprocess import open_calculator, open_explorer


@dataclass(frozen=True)
class Reply:
    text: str
    stop: bool = False
    ok: bool = True
    notice: str = ""


@dataclass(frozen=True)
class Command:
    description: str
    run: Callable[[], str]
    phrases: tuple[str, ...]


COMMANDS = {
    "open_calculator": Command(
        "Запустити калькулятор Windows.", open_calculator, ("калькулятор",)
    ),
    "open_explorer": Command(
        "Відкрити Провідник Windows.", open_explorer, ("провідник", "провідник файлів")
    ),
    "open_youtube": Command(
        "Відкрити головну сторінку YouTube у браузері.", open_youtube,
        ("youtube", "ютуб", "ютюб", "ю туб", "ю тюб"),
    ),
    "exit_assistant": Command(
        "Завершити лише роботу голосового асистента.", lambda: "До зустрічі!",
        ("завершити роботу", "заверши роботу", "вихід", "закрий асистента"),
    ),
}


def execute(name: str) -> Reply:
    command = COMMANDS.get(name)
    if command is None:
        return Reply("Ця дія недоступна.", ok=False)
    try:
        return Reply(command.run(), stop=name == "exit_assistant")
    except OSError:
        return Reply("Не вдалося виконати команду. Перевірте програми Windows.", ok=False)


def local_reply(text: str) -> Reply:
    phrase = " ".join(text.casefold().split()).strip(" .!?,")
    phrase = phrase.removeprefix("будь ласка, ").removeprefix("будь ласка ")
    for name, command in COMMANDS.items():
        if phrase in command.phrases:
            return execute(name)
        if name != "exit_assistant" and any(
            phrase == f"{verb} {noun}"
            for verb in ("відкрий", "відкрити", "запусти", "запустити", "увімкни")
            for noun in command.phrases
        ):
            return execute(name)
    return Reply("Скажіть «Калькулятор», «Провідник», «Ютуб» або «Завершити роботу».", ok=False)

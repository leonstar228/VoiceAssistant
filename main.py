import os
from pathlib import Path
from tkinter import Tk

from dotenv import dotenv_values

from ai.agent import Agent, DEFAULT_MODEL
from ui.app import AssistantWindow


def create_agent() -> Agent:
    # Не додаємо секрети з файлу до середовища запущених програм.
    settings = dotenv_values(Path(__file__).with_name(".env"))
    key = next((
        value.strip()
        for source in (os.environ, settings)
        for name in ("GOOGLE_API_KEY", "GEMINI_API_KEY")
        if (value := source.get(name)) and value.strip()
    ), "")
    model = os.getenv("GEMINI_MODEL") or settings.get("GEMINI_MODEL") or DEFAULT_MODEL
    return Agent(key, model)


def main():
    agent = create_agent()
    root = Tk()
    AssistantWindow(root, agent)
    root.mainloop()


if __name__ == "__main__":
    main()

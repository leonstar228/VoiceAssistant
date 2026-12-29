import sys
import tkinter as tk
from pathlib import Path
from time import monotonic, sleep
from unittest.mock import patch

import pytest

from ai.agent import Agent
from ui.app import AssistantWindow


@pytest.mark.skipif(sys.platform != "win32", reason="Потрібен Windows")
def test_window(request):
    root = tk.Tk()
    if not request.config.getoption("--desktop"):
        root.withdraw()
    try:
        window = AssistantWindow(root, Agent())
        root.update()
        if request.config.getoption("--desktop"):
            from PIL import ImageGrab
            root.after(400, root.quit)
            root.mainloop()
            output = Path(__file__).resolve().parents[2] / "reports"
            output.mkdir(exist_ok=True)
            ImageGrab.grab(window=int(root.frame(), 16)).save(output / "assistant.png")
        window.voice.set(False)
        with patch("core.webprocess.webbrowser.open", return_value=True) as browser:
            window.entry.insert(0, "Ютуб")
            window.submit()
            window.start("Ютуб")
            deadline = monotonic() + 3
            while window.busy and monotonic() < deadline:
                root.update()
                sleep(0.01)
            assert not window.busy
            assert window.command.get("1.0", "end-1c") == "Ютуб"
            assert window.reply.get("1.0", "end-1c") == "Відкриваю YouTube."
            browser.assert_called_once()
    finally:
        root.destroy()

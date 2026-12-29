from unittest.mock import patch

import pytest

from service.commands import local_reply


@pytest.mark.parametrize(("text", "program"), [
    (" КАЛЬКУЛЯТОР! ", "calc.exe"),
    ("Будь ласка, відкрий калькулятор.", "calc.exe"),
    ("Запусти провідник", "explorer.exe"),
    ("Провідник", "explorer.exe"),
])
def test_app(text, program):
    with patch("tools.pcprocess.subprocess.Popen") as popen:
        assert local_reply(text).ok
        popen.assert_called_once_with([program])


@pytest.mark.parametrize("text", ["Відкрий Ютуб", "ютюб", "YouTube"])
def test_browser(text):
    with patch("core.webprocess.webbrowser.open", return_value=True) as browser:
        assert local_reply(text).ok
        browser.assert_called_once_with("https://www.youtube.com/")


def test_no_arbitrary_launch():
    with patch("tools.pcprocess.subprocess.Popen") as popen:
        for text in ("не відкривай калькулятор", "cmd.exe", "калькулятор & calc.exe", ""):
            assert not local_reply(text).ok
        popen.assert_not_called()


def test_failure():
    with patch("tools.pcprocess.subprocess.Popen", side_effect=OSError):
        assert not local_reply("провідник").ok
    with patch("core.webprocess.webbrowser.open", return_value=False):
        assert not local_reply("YouTube").ok


def test_exit():
    assert local_reply("Завершити роботу.").stop
    assert not local_reply("не завершити роботу").stop

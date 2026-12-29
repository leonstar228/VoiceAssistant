from pathlib import Path
import re
import sys
from time import monotonic, sleep

import pytest

from service.commands import local_reply


TESTS = Path(__file__).resolve().parents[1]
REPORTS = TESTS.parent / "reports"
BASELINE = TESTS / "resources/baselines/resultAfterEnter.png"
ACTUAL = REPORTS / "actualData/resultAfterEnter.png"
DIFF = REPORTS / "result/diff.png"


@pytest.mark.desktop
@pytest.mark.parametrize("live", [False, True], ids=["local", "voice-gemini"])
def test_calculator(request, live):
    if sys.platform != "win32" or not request.config.getoption("--desktop"):
        pytest.skip("Для перевірки калькулятора у Windows додайте --desktop")
    if live and not request.config.getoption("--live"):
        pytest.skip("Для мережевого тесту додайте --live")

    import cv2
    import numpy as np
    import pyautogui
    import pygetwindow as gw
    import win32con
    import win32gui
    from pywinauto import Desktop

    before = gw.getAllWindows()
    if live:
        reply, events = voice_command()
    else:
        assert local_reply("Калькулятор").ok
    deadline = monotonic() + 12
    while monotonic() < deadline:
        window = next((w for w in gw.getAllWindows()
                       if w not in before and w.title in ("Калькулятор", "Calculator")), None)
        if window:
            break
        sleep(0.15)
    else:
        if live:
            assert "калькулятор" in events["command"].casefold()
            assert events["calls"] == 1
            assert reply.ok and not reply.notice
        pytest.fail("Нове вікно калькулятора не знайдено.")

    try:
        if live:
            assert events["calls"] == 1
            assert reply.ok and not reply.notice and reply.text.strip()
            assert "notice" not in events
            assert "калькулятор" in events["command"].casefold()
            assert events["reply"] == reply.text
        calc = Desktop(backend="uia").window(handle=window._hWnd)
        for key in ("num2", "num5", "plus", "num2", "num5", "equal"):
            calc.child_window(auto_id=key + "Button").wait("enabled", timeout=5).invoke()
        sleep(0.8)
        results = calc.child_window(auto_id="CalculatorResults")
        display = results.window_text()
        assert re.findall(r"\d+", display) == ["50"], display
        display_bottom = results.rectangle().bottom - window.top - 10
        ACTUAL.parent.mkdir(exist_ok=True, parents=True)
        # Показуємо лише створений тестом калькулятор поверх інших вікон без зміни фокуса.
        win32gui.SetWindowPos(window._hWnd, win32con.HWND_TOPMOST, 0, 0, 0, 0,
                             win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_NOACTIVATE)
        sleep(0.3)
        pyautogui.screenshot(str(ACTUAL), region=(
            window.left + 10, window.top + 10, window.width - 20, window.height - 20,
        ))
    finally:
        window.close()

    assert BASELINE.exists(), f"Перевірте, що на знімку {ACTUAL} є 50, і збережіть еталон {BASELINE}."
    baseline = cv2.imread(str(BASELINE))
    actual = cv2.imread(str(ACTUAL))
    assert baseline is not None and actual is not None
    assert baseline.shape == actual.shape, "Розмір вікна змінився."
    # Заголовок та підсвічування клавіш змінюються залежно від фокуса.
    display_top = display_bottom // 3
    assert 0 < display_top < display_bottom <= actual.shape[0]
    baseline = baseline[display_top:display_bottom]
    actual = actual[display_top:display_bottom]
    DIFF.parent.mkdir(exist_ok=True, parents=True)
    assert cv2.imwrite(str(DIFF), cv2.absdiff(baseline, actual))
    assert np.array_equal(baseline, actual), f"Знімок відрізняється від еталона. Див. {DIFF}"


def voice_command():
    """Справжні мережеві сервіси, синтезований звук замість запису кімнати."""
    from io import BytesIO
    from unittest.mock import patch
    import os
    import wave

    from main import create_agent
    from service import speech
    from service.assistant import run_turn
    from service.commands import execute

    agent = create_agent()
    if agent.client is None:
        pytest.fail("Для мережевого тесту потрібен ключ Gemini.")
    events = {}
    mixer = speech.pygame.mixer
    try:
        with patch.dict(os.environ, SDL_AUDIODRIVER="dummy"):
            mixer.init(frequency=16000, size=-16, channels=1)
            mp3 = BytesIO()
            speech.gTTS("Відкрий калькулятор", lang="uk", timeout=8).write_to_fp(mp3)
            mp3.seek(0)
            pcm = mixer.Sound(file=mp3).get_raw()
            audio = BytesIO()
            with wave.open(audio, "wb") as output:
                output.setparams((1, 2, 16000, 0, "NONE", ""))
                output.writeframes(bytes(32000) + pcm + bytes(32000))
            audio.seek(0)

            def calculator_only(name):
                assert name == "open_calculator"
                return execute(name)

            with patch.object(speech.sr, "Microphone", return_value=speech.sr.AudioFile(audio)), \
                    patch("ai.agent.execute", side_effect=calculator_only) as action:
                reply = run_turn(agent, None, True, events.__setitem__)
                events["calls"] = action.call_count
                return reply, events
    finally:
        mixer.quit()
        agent.client.close()

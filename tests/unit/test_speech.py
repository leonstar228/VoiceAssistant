from unittest.mock import Mock, patch

import pytest

from ai.agent import Agent
from service import speech
from service.assistant import run_turn


def test_voice_turn_in_order():
    events = []
    with patch.object(speech.sr, "Microphone"), patch.object(speech.sr, "Recognizer") as cls, \
            patch.object(speech, "speak", side_effect=lambda msg: events.append(msg)), \
            patch("tools.pcprocess.subprocess.Popen", side_effect=lambda args: events.append(args)):
        recognizer = cls.return_value
        recognizer.recognize_google.return_value = "Калькулятор"
        result = run_turn(Agent(), None, True, lambda event, msg: events.append(event))
        assert recognizer.dynamic_energy_threshold is False
        recognizer.recognize_google.assert_called_once_with(
            recognizer.listen.return_value, language="uk-UA", endpoint=speech.ENDPOINT,
        )
        assert events == ["status"] * 3 + [
            "command", "status", ["calc.exe"], "reply", "status", result.text
        ]


def test_mute_and_text():
    with patch.object(speech, "listen") as mic, patch.object(speech, "speak") as speaker:
        assert run_turn(Agent(), "вихід", False, Mock()).stop
        mic.assert_not_called()
        speaker.assert_not_called()


def test_speech_error_still_exits():
    notify = Mock()
    with patch.object(speech, "speak", side_effect=speech.SpeechError("помилка")):
        assert run_turn(Agent(), "вихід", True, notify).stop
        notify.assert_called_with("notice", "помилка")


def test_mic_error():
    with patch.object(speech.sr, "Microphone", side_effect=OSError):
        with pytest.raises(speech.SpeechError, match="мікрофон"):
            speech.listen(Mock())


def test_ukrainian_synthesis():
    with patch.object(speech, "gTTS") as tts, patch.object(speech.pygame, "mixer") as mixer:
        mixer.music.get_busy.return_value = False
        speech.speak("Привіт")
        tts.assert_called_once_with(text="Привіт", lang="uk", timeout=8)
        mixer.music.play.assert_called_once()
        mixer.music.unload.assert_called_once()

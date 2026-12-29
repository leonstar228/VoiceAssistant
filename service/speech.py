from collections.abc import Callable
from io import BytesIO
import os
from time import sleep

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame
import speech_recognition as sr
from gtts import gTTS, gTTSError

ENDPOINT = "https://www.google.com/speech-api/v2/recognize"


class SpeechError(Exception):
    """Повідомлення для користувача про проблему зі звуком."""


def listen(status: Callable[[str], None]) -> str:
    recognizer = sr.Recognizer()
    recognizer.operation_timeout = 10
    try:
        status("Налаштовую мікрофон…")
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            # Під час фрази гучний початок не має піднімати поріг для наступних слів.
            recognizer.dynamic_energy_threshold = False
            status("Слухаю…")
            audio = recognizer.listen(source, timeout=10, phrase_time_limit=8)
    except sr.WaitTimeoutError as error:
        raise SpeechError("Не почув команди. Спробуйте ще раз.") from error
    except (OSError, AttributeError, AssertionError) as error:
        raise SpeechError("Перевірте мікрофон і дозвіл на запис у Windows.") from error

    try:
        status("Розпізнаю команду…")
        return recognizer.recognize_google(audio, language="uk-UA", endpoint=ENDPOINT).strip()
    except sr.UnknownValueError as error:
        raise SpeechError("Не вдалося розпізнати слова. Повторіть команду.") from error
    except (sr.RequestError, OSError) as error:
        raise SpeechError("Сервіс розпізнавання недоступний. Введіть команду текстом.") from error


def speak(text: str) -> None:
    try:
        with BytesIO() as audio:
            gTTS(text=text, lang="uk", timeout=8).write_to_fp(audio)
            audio.seek(0)
            pygame.mixer.init()
            pygame.mixer.music.load(audio, "mp3")
            try:
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy():
                    sleep(0.05)
            finally:
                pygame.mixer.music.unload()
    except (gTTSError, OSError, pygame.error, ValueError) as error:
        raise SpeechError("Немає озвучення. Перевірте інтернет і пристрій виводу.") from error

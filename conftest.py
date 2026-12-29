def pytest_addoption(parser):
    parser.addoption("--desktop", action="store_true", help="Перевірити вікна асистента й калькулятора")
    parser.addoption("--live", action="store_true", help="Перевірити розпізнавання, Gemini та gTTS онлайн")

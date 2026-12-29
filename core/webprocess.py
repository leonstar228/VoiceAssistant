import webbrowser


def open_youtube() -> str:
    if not webbrowser.open("https://www.youtube.com/"):
        raise OSError("Браузер не прийняв запит.")
    return "Відкриваю YouTube."

import subprocess


def open_calculator() -> str:
    subprocess.Popen(["calc.exe"])
    return "Запускаю калькулятор."


def open_explorer() -> str:
    subprocess.Popen(["explorer.exe"])
    return "Відкриваю Провідник."

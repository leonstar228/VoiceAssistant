import logging
from queue import SimpleQueue
from threading import Thread
import tkinter as tk

from ai.agent import Agent
from service.assistant import run_turn
from service.speech import SpeechError


BG, INK, MUTED = "#f4f6fc", "#18213b", "#586683"
BLUE, LINE = "#4054dc", "#dce2ef"


def font(size, bold=False):
    return ("Segoe UI", -size, "bold" if bold else "normal")


def button(parent, text, action, bg="white", fg=INK):
    return tk.Button(
        parent, text=text, command=action, fg=fg, bg=bg, font=font(15, True),
        activeforeground=fg, activebackground="#e7ebff" if bg == "white" else "#3044cf",
        relief="flat", bd=0, cursor="hand2", padx=12, pady=10,
    )


class AssistantWindow:
    def __init__(self, root: tk.Tk, agent: Agent):
        self.root = root
        self.agent = agent
        self.events = SimpleQueue()
        self.busy = False
        self.voice = tk.BooleanVar(root, True)
        self.repeat = tk.BooleanVar(root, False)
        self.controls = []
        root.title("VoiceAssistant")
        root.configure(bg=BG)
        root.minsize(540, 620)
        root.geometry("590x650")

        header = tk.Frame(root, bg=BG)
        header.pack(fill="x", padx=30, pady=(22, 0))
        tk.Label(header, text="VoiceAssistant", bg=BG, fg=INK, font=font(23, True)).pack(side="left")
        mode = "Gemini" if agent.client else "Локальні команди"
        tk.Label(header, text=mode, fg=BLUE, bg="#e6eaff", padx=12, pady=5,
                 font=font(13, True)).pack(side="right")

        self.mic = tk.Canvas(root, width=452, height=156, bg=BG, highlightthickness=0)
        self.mic.pack(pady=(11, 0))
        self.draw_mic(False)
        self.mic.bind("<Button-1>", lambda event: self.start())
        root.bind("<F2>", lambda event: self.start())
        self.status = tk.Label(root, text="Натисніть мікрофон або F2",
                               font=font(20, True), fg=INK, bg=BG)
        self.status.pack()
        tk.Label(root, text="Скажіть «Відкрий калькулятор» або «Завершити роботу»",
                 font=font(14), fg=MUTED, bg=BG).pack(pady=(3, 15))

        card = tk.Frame(root, bg="white", highlightthickness=1, highlightbackground=LINE)
        card.pack(fill="both", expand=True, padx=30)
        self.command = self.row(card, "Ви", "Команди ще немає")
        tk.Frame(card, bg=LINE, height=1).pack(fill="x", padx=18)
        self.reply = self.row(card, "Асистент", "Чим можу допомогти?")

        self.notice = tk.Label(root, text="", fg="#a23d16", bg=BG, font=font(13))
        self.notice.pack(pady=4)
        shortcuts = tk.Frame(root, bg=BG)
        shortcuts.pack(fill="x", padx=30)
        for i, name in enumerate(("Калькулятор", "Провідник", "YouTube")):
            item = button(shortcuts, name, lambda name=name: self.start(name), fg=BLUE)
            item.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0))
            shortcuts.columnconfigure(i, weight=1, uniform="shortcut")
            self.controls.append(item)

        form = tk.Frame(root, bg="white", highlightbackground=LINE, highlightthickness=1)
        form.pack(fill="x", padx=30, pady=(12, 8))
        self.entry = tk.Entry(form, font=font(16), fg=INK, bg="white", relief="flat")
        self.entry.pack(side="left", padx=14, fill="x", expand=True)
        self.entry.bind("<Return>", self.submit)
        send = button(form, "Виконати", self.submit, BLUE, "white")
        send.pack(side="right", padx=4, pady=4)
        self.controls.extend([send, self.entry])

        options = tk.Frame(root, bg=BG)
        options.pack(fill="x", padx=28, pady=(0, 18))
        for title, value, side in (("Озвучувати відповіді", self.voice, "left"),
                                   ("Слухати далі", self.repeat, "right")):
            tk.Checkbutton(options, variable=value, text=title, bg=BG, activebackground=BG,
                           fg=MUTED, font=font(14), cursor="hand2").pack(side=side)

    @staticmethod
    def row(parent, title, text):
        line = tk.Frame(parent, bg="white")
        line.pack(fill="both", expand=True, padx=18, pady=8)
        tk.Label(line, text=title, bg="white", fg=MUTED, font=font(14, True),
                 width=9, height=2, anchor="nw").pack(side="left")
        field = tk.Text(line, bg="white", fg=INK, bd=0, highlightthickness=0,
                        font=font(16), height=2, width=1, wrap="word")
        field.pack(side="left", fill="x", expand=True)
        AssistantWindow.set_text(field, text)
        return field

    @staticmethod
    def set_text(field, text):
        field.config(state="normal")
        field.delete("1.0", "end")
        field.insert("1.0", text)
        field.config(state="disabled")

    def draw_mic(self, busy):
        canvas = self.mic
        canvas.delete("all")
        canvas.config(cursor="watch" if busy else "hand2")
        color = "#098277" if busy else BLUE
        for side in (-1, 1):
            for i, h in enumerate((14, 26, 38, 17, 30, 12, 21, 8, 16, 5, 9, 3)):
                x = 226 + side * (85 + 11 * i)
                canvas.create_line(x, 78-h, x, 78+h, width=5, capstyle="round",
                                   fill=color if busy else "#a4aff6")
        for radius, fill in ((70, "#e3e8ff"), (59, "#cbd4ff"), (51, color)):
            canvas.create_oval(226-radius, 78-radius, 226+radius, 78+radius, fill=fill, outline="")
        canvas.create_line(226, 60, 226, 78, fill="white", width=18, capstyle="round")
        canvas.create_arc(209, 60, 243, 94, start=180, extent=180, outline="white",
                          width=4, style="arc")
        canvas.create_line(226, 94, 226, 103, width=4, fill="white")
        canvas.create_line(215, 103, 237, 103, width=4, fill="white", capstyle="round")

    def submit(self, event=None):
        text = self.entry.get().strip()
        if text and not self.busy:
            self.entry.delete(0, "end")
            self.start(text)

    def start(self, text=None):
        if self.busy:
            return
        self.busy = True
        self.draw_mic(True)
        self.notice.config(text="")
        self.set_text(self.command, "…")
        self.set_text(self.reply, "…")
        for control in self.controls:
            control.configure(state="disabled")
        Thread(target=self.worker, args=(text, self.voice.get()), daemon=True).start()
        self.root.after(40, self.poll)

    def worker(self, text, voice):
        def notify(event, message):
            self.events.put((event, message))

        try:
            reply = run_turn(self.agent, text, voice, notify)
            notify("done", "exit" if reply.stop else "repeat" if text is None else "ready")
        except SpeechError as error:
            notify("command", "Голосова команда")
            notify("reply", str(error))
            notify("done", "ready")
        except Exception as error:
            logging.error("Assistant: %s", type(error).__name__)
            notify("reply", "Не вдалося обробити команду. Спробуйте ще раз.")
            notify("done", "ready")

    def poll(self):
        while not self.events.empty():
            event, message = self.events.get()
            if event == "done":
                if message == "exit":
                    self.root.destroy()
                    return
                self.busy = False
                self.status.config(text="Натисніть мікрофон або F2")
                self.draw_mic(False)
                for control in self.controls:
                    control.configure(state="normal")
                if message == "repeat" and self.repeat.get():
                    self.start()
                return
            if event in ("command", "reply"):
                self.set_text(getattr(self, event), message)
            else:
                getattr(self, event).config(text=message)
        self.root.after(40, self.poll)


import tkinter as tk

from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

from core.learning_assistant import LearningAssistant
from core.speech_engine import SpeechEngine


BG = "#0b1220"
PANEL = "#172337"
BLUE = "#38bdf8"
GREEN = "#4ade80"
WHITE = "#e2e8f0"


class AssistantDashboard:

    def __init__(self, root):

        self.root = root

        self.assistant = LearningAssistant()
        self.speech = SpeechEngine()

        self.last_response = ""

        root.title(
            "SignBridge AI - Learning Assistant"
        )

        root.geometry("1050x720")
        root.minsize(800, 600)
        root.configure(bg=BG)

        self.language = tk.StringVar(value="ASL")

        self.status = tk.StringVar(
            value="Assistant ready | Offline mode"
        )

        self.create_interface()

        self.add_message(
            "Assistant",
            "Welcome to SignBridge AI! "
            "Ask me about your learning progress, "
            "practice recommendations or difficulty."
        )

        root.protocol(
            "WM_DELETE_WINDOW",
            self.close
        )

    def create_interface(self):

        header = tk.Frame(
            self.root,
            bg=PANEL,
            pady=15
        )

        header.pack(fill="x")

        tk.Label(
            header,
            text="SIGNBRIDGE LEARNING ASSISTANT",
            font=("Segoe UI", 22, "bold"),
            bg=PANEL,
            fg=BLUE
        ).pack()

        tk.Label(
            header,
            text="Personalized Practice | ASL + ISL",
            font=("Segoe UI", 11),
            bg=PANEL,
            fg=WHITE
        ).pack(pady=5)

        body = tk.Frame(
            self.root,
            bg=BG
        )

        body.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=15
        )

        sidebar = tk.Frame(
            body,
            bg=PANEL,
            width=260
        )

        sidebar.pack(
            side="left",
            fill="y",
            padx=(0, 12)
        )

        sidebar.pack_propagate(False)

        tk.Label(
            sidebar,
            text="SELECT LANGUAGE",
            font=("Segoe UI", 11, "bold"),
            bg=PANEL,
            fg=BLUE
        ).pack(pady=12)

        selector = ttk.Combobox(
            sidebar,
            textvariable=self.language,
            values=["ASL", "ISL"],
            state="readonly",
            width=18
        )

        selector.pack(pady=5)

        selector.bind(
            "<<ComboboxSelected>>",
            self.change_language
        )

        tk.Label(
            sidebar,
            text="QUICK QUESTIONS",
            font=("Segoe UI", 11, "bold"),
            bg=PANEL,
            fg=BLUE
        ).pack(pady=15)

        questions = [

            ("My Progress", "Show my progress"),

            ("Practice Plan", "What should I practice?"),

            ("Weak Signs", "What are my weak signs?"),

            ("Strong Signs", "What are my strong signs?"),

            ("Difficulty", "Recommend difficulty"),

            ("Accuracy", "What is my accuracy?"),

            ("Recognition Tips", "Camera recognition tips"),

            ("XP and Levels", "Explain XP and levels")

        ]

        for title, question in questions:

            tk.Button(
                sidebar,
                text=title,
                command=lambda q=question: self.ask(q),
                bg="#24354d",
                fg=WHITE,
                activebackground="#334155",
                activeforeground=WHITE,
                relief="flat",
                font=("Segoe UI", 10),
                cursor="hand2",
                pady=7
            ).pack(
                fill="x",
                padx=12,
                pady=4
            )

        main = tk.Frame(
            body,
            bg=BG
        )

        main.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.chat = ScrolledText(
            main,
            wrap="word",
            bg=PANEL,
            fg=WHITE,
            font=("Segoe UI", 12),
            relief="flat",
            padx=15,
            pady=15,
            state="disabled"
        )

        self.chat.pack(
            fill="both",
            expand=True
        )

        self.chat.tag_configure(
            "user",
            foreground=BLUE
        )

        self.chat.tag_configure(
            "assistant",
            foreground=GREEN
        )

        input_frame = tk.Frame(
            main,
            bg=BG
        )

        input_frame.pack(
            fill="x",
            pady=10
        )

        self.entry = tk.Entry(
            input_frame,
            bg=PANEL,
            fg=WHITE,
            insertbackground=WHITE,
            font=("Segoe UI", 12),
            relief="flat"
        )

        self.entry.pack(
            side="left",
            fill="x",
            expand=True,
            ipady=10
        )

        self.entry.bind(
            "<Return>",
            lambda event: self.send()
        )

        tk.Button(
            input_frame,
            text="SEND",
            command=self.send,
            bg="#2563eb",
            fg="white",
            relief="flat",
            padx=18,
            pady=8
        ).pack(
            side="right",
            padx=(8, 0)
        )

        actions = tk.Frame(
            main,
            bg=BG
        )

        actions.pack(fill="x")

        tk.Button(
            actions,
            text="Speak Response",
            command=self.speak,
            bg="#166534",
            fg="white",
            relief="flat",
            pady=7,
            padx=12
        ).pack(side="left")

        tk.Button(
            actions,
            text="Clear Chat",
            command=self.clear_chat,
            bg="#334155",
            fg="white",
            relief="flat",
            pady=7,
            padx=12
        ).pack(side="left", padx=8)

        tk.Label(
            self.root,
            textvariable=self.status,
            bg=PANEL,
            fg=GREEN,
            font=("Segoe UI", 10),
            pady=10
        ).pack(fill="x")

    def add_message(self, sender, message):

        self.chat.configure(state="normal")

        tag = (
            "user" if sender == "You"
            else "assistant"
        )

        self.chat.insert(
            "end",
            f"{sender}\n",
            tag
        )

        self.chat.insert(
            "end",
            message + "\n\n"
        )

        self.chat.configure(state="disabled")

        self.chat.see("end")

    def ask(self, question):

        if not question.strip():

            return

        self.add_message("You", question)

        try:

            response = self.assistant.ask(question)

            self.last_response = response

            self.add_message(
                "Assistant",
                response
            )

            self.status.set(
                "Response generated | Offline mode"
            )

        except Exception as error:

            self.add_message(
                "Assistant",
                f"Unable to read practice data: {error}"
            )

    def send(self):

        question = self.entry.get().strip()

        self.entry.delete(0, "end")

        self.ask(question)

    def change_language(self, event=None):

        language = self.language.get()

        self.assistant.engine.set_language(
            language
        )

        self.last_response = ""

        self.speech.clear_queue()

        self.add_message(
            "Assistant",
            f"Switched to {language} practice."
        )

    def speak(self):

        if not self.last_response:

            self.status.set(
                "No response to speak."
            )

            return

        if self.speech.speak(self.last_response):

            self.status.set(
                "Response queued for speech."
            )

        else:

            self.status.set(
                "Speech engine unavailable."
            )

    def clear_chat(self):

        self.chat.configure(state="normal")

        self.chat.delete("1.0", "end")

        self.chat.configure(state="disabled")

        self.last_response = ""

        self.speech.clear_queue()

        self.status.set("Chat cleared.")

    def close(self):

        self.speech.close()

        self.root.destroy()


if __name__ == "__main__":

    root = tk.Tk()

    app = AssistantDashboard(root)

    root.mainloop()

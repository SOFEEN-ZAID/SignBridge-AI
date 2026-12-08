
import os
import tkinter as tk

from tkinter import ttk, messagebox

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import (
    FigureCanvasTkAgg
)

from core.analytics_engine import (
    AnalyticsEngine,
    REPORT_DIR
)


BG = "#0b1220"
PANEL = "#172337"
BLUE = "#38bdf8"
GREEN = "#4ade80"
WHITE = "#e2e8f0"
GRAY = "#94a3b8"
YELLOW = "#fbbf24"


class AnalyticsDashboard:

    def __init__(self, root):

        self.root = root

        self.engine = AnalyticsEngine()

        self.data = {}

        self.language = tk.StringVar(value="ASL")

        self.status = tk.StringVar(
            value="Analytics ready"
        )

        self.root.title(
            "SignBridge AI Pro - Analytics"
        )

        self.root.geometry("1200x800")

        self.root.minsize(850, 650)

        self.root.configure(bg=BG)

        self.create_interface()

        self.refresh()

    def create_interface(self):

        header = tk.Frame(
            self.root,
            bg=PANEL,
            pady=12
        )

        header.pack(fill="x")

        tk.Label(
            header,
            text="SIGNBRIDGE AI PRO",
            font=("Segoe UI", 25, "bold"),
            fg=BLUE,
            bg=PANEL
        ).pack()

        tk.Label(
            header,
            text="ADVANCED ANALYTICS CENTER",
            font=("Segoe UI", 12),
            fg=WHITE,
            bg=PANEL
        ).pack(pady=4)

        toolbar = tk.Frame(
            self.root,
            bg=BG
        )

        toolbar.pack(
            fill="x",
            padx=15,
            pady=10
        )

        tk.Label(
            toolbar,
            text="Language:",
            bg=BG,
            fg=WHITE
        ).pack(side="left")

        selector = ttk.Combobox(
            toolbar,
            textvariable=self.language,
            values=["ASL", "ISL"],
            state="readonly",
            width=10
        )

        selector.pack(
            side="left",
            padx=8
        )

        selector.bind(
            "<<ComboboxSelected>>",
            lambda event: self.render()
        )

        for title, command in [

            ("Refresh", self.refresh),

            ("Export Reports", self.export_reports),

            ("Open Reports", self.open_reports)

        ]:

            tk.Button(
                toolbar,
                text=title,
                command=command,
                bg="#2563eb",
                fg="white",
                relief="flat",
                padx=12,
                pady=6
            ).pack(
                side="right",
                padx=4
            )

        # Statistics cards

        self.cards = tk.Frame(
            self.root,
            bg=BG
        )

        self.cards.pack(
            fill="x",
            padx=12,
            pady=5
        )

        self.card_values = {}

        card_titles = [

            "Dataset Images",

            "Saved Sentences",

            "Practice Attempts",

            "Practice Accuracy"

        ]

        for index, title in enumerate(card_titles):

            self.cards.columnconfigure(
                index,
                weight=1
            )

            card = tk.Frame(
                self.cards,
                bg=PANEL,
                pady=12
            )

            card.grid(
                row=0,
                column=index,
                sticky="nsew",
                padx=4
            )

            tk.Label(
                card,
                text=title,
                bg=PANEL,
                fg=GRAY,
                font=("Segoe UI", 10)
            ).pack()

            value = tk.Label(
                card,
                text="--",
                bg=PANEL,
                fg=GREEN,
                font=("Segoe UI", 22, "bold")
            )

            value.pack(pady=5)

            self.card_values[title] = value

        # Dashboard tabs

        style = ttk.Style()

        style.configure(
            "Treeview",
            rowheight=28
        )

        self.tabs = ttk.Notebook(
            self.root
        )

        self.tabs.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=10
        )

        self.model_tab = tk.Frame(
            self.tabs,
            bg=BG
        )

        self.dataset_tab = tk.Frame(
            self.tabs,
            bg=BG
        )

        self.learning_tab = tk.Frame(
            self.tabs,
            bg=BG
        )

        self.recognition_tab = tk.Frame(
            self.tabs,
            bg=BG
        )

        self.tabs.add(
            self.model_tab,
            text="Model Performance"
        )

        self.tabs.add(
            self.dataset_tab,
            text="Dataset Analytics"
        )

        self.tabs.add(
            self.learning_tab,
            text="Learning Performance"
        )

        self.tabs.add(
            self.recognition_tab,
            text="Recognition Statistics"
        )

        # Model table

        self.model_table = self.create_table(

            self.model_tab,

            ["Model", "Accuracy", "Status"],

            [260, 120, 230]

        )

        # Dataset chart

        self.dataset_figure = Figure(
            figsize=(9, 4),
            dpi=100,
            facecolor=BG
        )

        self.dataset_canvas = FigureCanvasTkAgg(
            self.dataset_figure,
            master=self.dataset_tab
        )

        self.dataset_canvas.get_tk_widget().pack(
            fill="both",
            expand=True
        )

        # Learning table

        self.learning_table = self.create_table(

            self.learning_tab,

            [
                "Sign",
                "Attempts",
                "Correct",
                "Accuracy",
                "Level"
            ],

            [70, 100, 100, 100, 180]

        )

        # Recognition statistics

        self.recognition_text = tk.Text(
            self.recognition_tab,
            bg=PANEL,
            fg=WHITE,
            font=("Segoe UI", 13),
            relief="flat",
            padx=20,
            pady=20,
            state="disabled"
        )

        self.recognition_text.pack(
            fill="both",
            expand=True
        )

        tk.Label(
            self.root,
            textvariable=self.status,
            bg=PANEL,
            fg=GREEN,
            pady=8
        ).pack(fill="x")

    def create_table(
        self,
        parent,
        columns,
        widths
    ):

        container = tk.Frame(
            parent,
            bg=BG
        )

        container.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        table = ttk.Treeview(
            container,
            columns=columns,
            show="headings"
        )

        for column, width in zip(
            columns,
            widths
        ):

            table.heading(
                column,
                text=column
            )

            table.column(
                column,
                width=width,
                anchor="center"
            )

        scrollbar = ttk.Scrollbar(
            container,
            orient="vertical",
            command=table.yview
        )

        table.configure(
            yscrollcommand=scrollbar.set
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        table.pack(
            side="left",
            fill="both",
            expand=True
        )

        return table

    def refresh(self):

        try:

            self.data = (
                self.engine.get_dashboard_data()
            )

            self.render()

            self.status.set(
                "Analytics refreshed successfully"
            )

        except Exception as error:

            messagebox.showerror(
                "Analytics Error",
                str(error)
            )

    def render(self):

        if not self.data:

            return

        language = self.language.get()

        analytics = self.data[language]

        dataset = next(

            item for item in self.data["datasets"]

            if item["language"] == language

        )

        values = {

            "Dataset Images":
                f"{dataset['total_images']:,}"
                if dataset["available"]
                else "Unavailable",

            "Saved Sentences":
                analytics["total_sentences"],

            "Practice Attempts":
                analytics["learning_attempts"],

            "Practice Accuracy":
                f"{analytics['learning_accuracy']:.1f}%"
                if analytics["learning_attempts"]
                else "No data"

        }

        for title, value in values.items():

            self.card_values[title].configure(
                text=str(value)
            )

        self.render_models(language)

        self.render_dataset(dataset)

        self.render_learning(language)

        self.render_recognition(analytics)

    def render_models(self, language):

        for item in self.model_table.get_children():

            self.model_table.delete(item)

        for model in self.data["models"]:

            if model["language"] != language:

                continue

            accuracy = (

                f"{model['accuracy']:.2f}%"

                if model["accuracy"] is not None

                else "N/A"

            )

            self.model_table.insert(
                "",
                "end",
                values=(

                    model["name"],

                    accuracy,

                    model["status"]

                )
            )

    def render_dataset(self, dataset):

        self.dataset_figure.clear()

        ax = self.dataset_figure.add_subplot(111)

        ax.set_facecolor(PANEL)

        distribution = dataset["distribution"]

        if distribution:

            ax.bar(

                list(distribution.keys()),

                list(distribution.values()),

                color=BLUE

            )

        else:

            ax.text(
                0.5,
                0.5,
                "No processed dataset available",
                color=WHITE,
                ha="center",
                va="center",
                transform=ax.transAxes
            )

        ax.set_title(

            f"{dataset['language']} Dataset Distribution",

            color=WHITE

        )

        ax.set_xlabel(
            "Alphabet",
            color=WHITE
        )

        ax.set_ylabel(
            "Images",
            color=WHITE
        )

        ax.tick_params(colors=WHITE)

        ax.grid(
            axis="y",
            alpha=0.15
        )

        for spine in ax.spines.values():

            spine.set_color(GRAY)

        self.dataset_figure.tight_layout()

        self.dataset_canvas.draw_idle()

    def render_learning(self, language):

        for item in self.learning_table.get_children():

            self.learning_table.delete(item)

        mastery = self.data[
            f"{language}_mastery"
        ]

        records = {

            item["sign"]: item

            for item in mastery

        }

        alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

        if language == "ASL":

            alphabet = alphabet.replace(
                "J", ""
            ).replace("Z", "")

        for sign in alphabet:

            item = records.get(sign)

            if item:

                values = (

                    sign,

                    item["attempts"],

                    item["correct"],

                    f"{item['accuracy']:.1f}%",

                    item["level"]

                )

            else:

                values = (

                    sign,

                    0,

                    0,

                    "N/A",

                    "Unpracticed"

                )

            self.learning_table.insert(
                "",
                "end",
                values=values
            )

    def render_recognition(self, analytics):

        text = (

            f"LANGUAGE: {analytics['language']}\n\n"

            f"Saved sentences: "
            f"{analytics['total_sentences']}\n\n"

            f"Recorded sessions: "
            f"{analytics['total_sessions']}\n\n"

            f"Recognized signs: "
            f"{analytics['recognized_signs']}\n\n"

            f"Session duration: "
            f"{analytics['total_duration_seconds']:.1f} seconds\n\n"

            f"Average model confidence: "
            f"{analytics['average_confidence']:.2f}%\n\n"

            f"Correct practice attempts: "
            f"{analytics['correct_attempts']}\n\n"

            f"Incorrect practice attempts: "
            f"{analytics['incorrect_attempts']}\n\n"

            "Note: Recognition history uses up to "
            "1000 saved records per query.\n"

            "Session statistics include only "
            "sessions saved to the database.\n"

            "Practice accuracy measures model agreement."

        )

        self.recognition_text.configure(
            state="normal"
        )

        self.recognition_text.delete(
            "1.0",
            "end"
        )

        self.recognition_text.insert(
            "end",
            text
        )

        self.recognition_text.configure(
            state="disabled"
        )

    def export_reports(self):

        try:

            self.status.set(
                "Generating reports..."
            )

            self.root.update_idletasks()

            files = self.engine.generate_all_reports()

            files.append(
                self.engine.export_dashboard_json()
            )

            self.status.set(
                f"Exported {len(files)} report files"
            )

            messagebox.showinfo(
                "Export Complete",
                "\n".join(
                    os.path.basename(path)
                    for path in files
                )
            )

        except Exception as error:

            self.status.set(
                "Report export failed"
            )

            messagebox.showerror(
                "Export Error",
                str(error)
            )

    def open_reports(self):

        try:

            os.startfile(
                str(REPORT_DIR)
            )

        except OSError as error:

            messagebox.showerror(
                "Folder Error",
                str(error)
            )


if __name__ == "__main__":

    root = tk.Tk()

    app = AnalyticsDashboard(root)

    root.mainloop()

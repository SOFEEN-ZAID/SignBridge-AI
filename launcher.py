
import os
import sys
import platform
import subprocess
import tkinter as tk

from pathlib import Path
from tkinter import messagebox


BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"


class SignBridgeLauncher:

    def __init__(self, root):

        self.root = root

        self.root.title(
            "SignBridge AI Pro - Control Center"
        )

        self.root.geometry("1100x760")
        self.root.minsize(850, 650)

        self.root.configure(bg="#0b1220")

        self.process = None
        self.process_name = None
        self.poll_job = None

        self.status = tk.StringVar(
            value="System ready"
        )

        self.create_interface()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.exit_application
        )

    # Main interface

    def create_interface(self):

        header = tk.Frame(
            self.root,
            bg="#111c2e",
            pady=16
        )

        header.pack(fill="x")

        tk.Label(
            header,
            text="SIGNBRIDGE AI PRO",
            font=("Segoe UI", 28, "bold"),
            fg="#38bdf8",
            bg="#111c2e"
        ).pack()

        tk.Label(
            header,
            text="Intelligent Sign Language Platform",
            font=("Segoe UI", 13),
            fg="#cbd5e1",
            bg="#111c2e"
        ).pack(pady=4)

        tk.Label(
            header,
            text="ASL + ISL | CNN + RF + LSTM + AUTO",
            font=("Segoe UI", 10),
            fg="#4ade80",
            bg="#111c2e"
        ).pack()

        content = tk.Frame(
            self.root,
            bg="#0b1220"
        )

        content.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=12
        )

        for column in range(2):

            content.columnconfigure(
                column,
                weight=1,
                uniform="columns"
            )

        for row in range(6):

            content.rowconfigure(
                row,
                weight=1
            )

        modules = [

            (
                "LIVE RECOGNITION PRO",
                "CNN, Random Forest, LSTM and AUTO",
                "#38bdf8",
                lambda: self.launch_script(
                    "live_recognition_pro.py"
                )
            ),

            (
                "LEARNING LAB",
                "Practice sign language alphabet",
                "#a78bfa",
                lambda: self.launch_script(
                    "learning_dashboard.py"
                )
            ),

                        (
                "AI LEARNING ASSISTANT",
                "Personalized feedback and practice plans",
                "#f472b6",
                lambda: self.launch_script(
                    "assistant_dashboard.py"
                )
            ),

            (
                "RECOGNITION HISTORY",
                "Search, speak, copy and export sentences",
                "#4ade80",
                lambda: self.launch_script(
                    "history_dashboard.py"
                )
            ),

                        (
                "AI ANALYTICS",
                "Interactive analytics and performance reports",
                "#fbbf24",
                lambda: self.launch_script(
                    "analytics_dashboard.py"
                )
            ),

            (
                "STATIC DATASET COLLECTOR",
                "Automatically collect alphabet samples",
                "#22d3ee",
                lambda: self.launch_script(
                    "auto_dataset_collector.py"
                )
            ),

            (
                "DYNAMIC DATASET COLLECTOR",
                "Automatically record movement sequences",
                "#f472b6",
                lambda: self.launch_script(
                    "auto_dynamic_capture.py"
                )
            ),

            (
                "DATASET VALIDATION",
                "Validate ASL and ISL image datasets",
                "#fb923c",
                lambda: self.launch_script(
                    "training/validate_dataset.py",
                    ["--language", "ALL"]
                )
            ),

            (
                "MODEL STATUS",
                "Check CNN, Random Forest and LSTM files",
                "#818cf8",
                self.show_model_status
            ),

            (
                "REPORTS",
                "Open generated evaluation reports",
                "#2dd4bf",
                self.open_reports
            ),

            (
                "SYSTEM INFORMATION",
                "View Python and system configuration",
                "#94a3b8",
                self.show_system_info
            )

        ]

        for index, module in enumerate(modules):

            title, description, color, command = module

            card = tk.Frame(
                content,
                bg="#172337",
                padx=12,
                pady=6,
                highlightthickness=1,
                highlightbackground="#26364d"
            )

            card.grid(
                row=index // 2,
                column=index % 2,
                sticky="nsew",
                padx=6,
                pady=5
            )

            tk.Button(
                card,
                text=title,
                command=command,
                font=("Segoe UI", 12, "bold"),
                bg="#172337",
                fg=color,
                activebackground="#24354d",
                activeforeground="white",
                relief="flat",
                cursor="hand2"
            ).pack(fill="x")

            tk.Label(
                card,
                text=description,
                font=("Segoe UI", 10),
                fg="#cbd5e1",
                bg="#172337",
                wraplength=360
            ).pack(pady=3)

        footer = tk.Frame(
            self.root,
            bg="#111c2e",
            pady=10
        )

        footer.pack(fill="x")

        tk.Label(
            footer,
            textvariable=self.status,
            fg="#4ade80",
            bg="#111c2e",
            font=("Segoe UI", 10)
        ).pack(side="left", padx=20)

        tk.Button(
            footer,
            text="EXIT",
            command=self.exit_application,
            bg="#dc2626",
            fg="white",
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            padx=25,
            pady=7,
            cursor="hand2"
        ).pack(side="right", padx=20)

    # Start application process

    def start_process(self, command, name):

        if (
            self.process is not None
            and self.process.poll() is None
        ):

            messagebox.showwarning(
                "Application Running",
                "Close the current module first."
            )

            return

        if self.poll_job is not None:

            self.root.after_cancel(
                self.poll_job
            )

            self.poll_job = None

        try:

            self.process = subprocess.Popen(
                command,
                cwd=str(BASE_DIR),
                creationflags=getattr(
                    subprocess,
                    "CREATE_NEW_CONSOLE",
                    0
                )
            )

            self.process_name = name

            self.status.set(
                f"Running: {name}"
            )

            self.poll_job = self.root.after(
                1000,
                self.check_process
            )

        except Exception as error:

            self.process = None

            self.status.set("Launch failed")

            messagebox.showerror(
                "Launch Error",
                str(error)
            )

    # Launch Python script

    def launch_script(self, filename, args=None):

        path = BASE_DIR / filename

        if not path.is_file():

            messagebox.showerror(
                "File Missing",
                f"File not found:\n{path}"
            )

            return

        command = [
            sys.executable,
            str(path)
        ]

        if args:

            command.extend(args)

        self.start_process(
            command,
            filename
        )

    # Launch Python module

    def launch_module(self, module):

        self.start_process(
            [
                sys.executable,
                "-m",
                module
            ],
            module
        )

    # Monitor running application

    def check_process(self):

        self.poll_job = None

        if self.process is None:

            return

        result = self.process.poll()

        if result is None:

            self.poll_job = self.root.after(
                1000,
                self.check_process
            )

            return

        if result == 0:

            self.status.set(
                f"Closed successfully: {self.process_name}"
            )

        else:

            self.status.set(
                f"Application exited with code {result}"
            )

        self.process = None
        self.process_name = None

    # Open report directory

    def open_reports(self):

        try:

            REPORT_DIR.mkdir(
                parents=True,
                exist_ok=True
            )

            os.startfile(str(REPORT_DIR))

        except OSError as error:

            messagebox.showerror(
                "Reports Error",
                str(error)
            )

    # Check model files

    def model_available(self, model, labels):

        return (
            (MODEL_DIR / model).is_file()
            and
            (MODEL_DIR / labels).is_file()
        )

    # Show trained model status

    def show_model_status(self):

        models = [

            (
                "ASL CNN",
                "asl_model.keras",
                "asl_labels.json"
            ),

            (
                "ISL CNN",
                "isl_model.keras",
                "isl_labels.json"
            ),

            (
                "ASL Random Forest",
                "asl_landmark_model.joblib",
                "asl_landmark_labels.json"
            ),

            (
                "ISL Random Forest",
                "isl_landmark_model.joblib",
                "isl_landmark_labels.json"
            ),

            (
                "ASL Improved Random Forest",
                "asl_landmark_improved.joblib",
                "asl_landmark_improved_labels.json"
            ),

            (
                "ASL LSTM",
                "asl_lstm.keras",
                "asl_lstm_labels.json"
            ),

            (
                "ISL LSTM",
                "isl_lstm.keras",
                "isl_lstm_labels.json"
            )

        ]

        window = tk.Toplevel(self.root)

        window.title("SignBridge AI - Model Status")
        window.geometry("650x590")
        window.configure(bg="#0f172a")

        tk.Label(
            window,
            text="AI MODEL STATUS",
            font=("Segoe UI", 22, "bold"),
            bg="#0f172a",
            fg="#38bdf8"
        ).pack(pady=18)

        available_count = 0

        for name, model, labels in models:

            available = self.model_available(
                model,
                labels
            )

            if available:

                available_count += 1

            row = tk.Frame(
                window,
                bg="#1e293b",
                padx=12,
                pady=10
            )

            row.pack(
                fill="x",
                padx=20,
                pady=4
            )

            tk.Label(
                row,
                text=name,
                font=("Segoe UI", 11, "bold"),
                fg="white",
                bg="#1e293b"
            ).pack(side="left")

            tk.Label(
                row,
                text=(
                    "AVAILABLE"
                    if available
                    else "NOT AVAILABLE"
                ),
                font=("Segoe UI", 10, "bold"),
                fg=(
                    "#4ade80"
                    if available
                    else "#fbbf24"
                ),
                bg="#1e293b"
            ).pack(side="right")

        improved_asl = self.model_available(
            "asl_landmark_improved.joblib",
            "asl_landmark_improved_labels.json"
        )

        original_asl = self.model_available(
            "asl_landmark_model.joblib",
            "asl_landmark_labels.json"
        )

        asl_dynamic = self.model_available(
            "asl_lstm.keras",
            "asl_lstm_labels.json"
        )

        isl_static = self.model_available(
            "isl_landmark_model.joblib",
            "isl_landmark_labels.json"
        )

        asl_static = improved_asl or original_asl

        if asl_static and asl_dynamic:

            auto_status = "ASL AUTO: Static + Dynamic"

        elif asl_static:

            auto_status = "ASL AUTO: Static only"

        else:

            auto_status = "ASL AUTO: Unavailable"

        isl_status = (
            "ISL AUTO: Static recognition"
            if isl_static
            else "ISL AUTO: Unavailable"
        )

        tk.Label(
            window,
            text=(
                f"{available_count}/{len(models)} "
                "model file pairs available\n"
                f"{auto_status}\n"
                f"{isl_status}"
            ),
            font=("Segoe UI", 11),
            fg="#38bdf8",
            bg="#0f172a"
        ).pack(pady=10)

        tk.Label(
            window,
            text="File availability only; runtime testing is separate.",
            font=("Segoe UI", 9),
            fg="#94a3b8",
            bg="#0f172a"
        ).pack()

        tk.Button(
            window,
            text="CLOSE",
            command=window.destroy,
            bg="#2563eb",
            fg="white",
            relief="flat",
            padx=20,
            pady=5
        ).pack(pady=8)

    # System information

    def show_system_info(self):

        information = (
            f"Operating System: {platform.system()}\n"
            f"OS Version: {platform.release()}\n"
            f"Architecture: {platform.machine()}\n"
            f"Python: {platform.python_version()}\n"
            f"CPU Threads: {os.cpu_count()}\n\n"
            f"Python Path:\n{sys.executable}\n\n"
            f"Project Directory:\n{BASE_DIR}\n\n"
            "Speech Engine: Windows SAPI5\n"
            "Database: SQLite\n"
            "Recognition: CNN, RF, LSTM, AUTO"
        )

        messagebox.showinfo(
            "System Information",
            information
        )

    # Exit launcher safely

    def exit_application(self):

        if (
            self.process is not None
            and self.process.poll() is None
        ):

            messagebox.showwarning(
                "Application Running",
                "Please close the running module first."
            )

            return

        if self.poll_job is not None:

            self.root.after_cancel(
                self.poll_job
            )

        self.root.destroy()


if __name__ == "__main__":

    root = tk.Tk()

    app = SignBridgeLauncher(root)

    root.mainloop()

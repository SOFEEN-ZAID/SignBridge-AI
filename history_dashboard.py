
import csv
import tkinter as tk

from tkinter import ttk, messagebox, filedialog

from core.database import Database
from core.speech_engine import SpeechEngine


class HistoryDashboard:

    def __init__(self, root):

        self.root = root

        self.database = Database()
        self.speech = SpeechEngine()

        self.root.title(
            "SignBridge AI Pro - Recognition History"
        )

        self.root.geometry("1100x700")
        self.root.minsize(800, 500)

        self.root.configure(bg="#0f172a")

        self.search = tk.StringVar()
        self.language = tk.StringVar(value="ALL")
        self.status = tk.StringVar(value="Ready")

        self.records = []

        self.create_interface()

        self.refresh()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close
        )

    def create_interface(self):

        tk.Label(
            self.root,
            text="SIGNBRIDGE AI PRO",
            font=("Segoe UI", 26, "bold"),
            bg="#0f172a",
            fg="#38bdf8"
        ).pack(pady=(20, 5))

        tk.Label(
            self.root,
            text="Recognition History Dashboard",
            font=("Segoe UI", 15),
            bg="#0f172a",
            fg="white"
        ).pack(pady=(0, 20))

        filters = tk.Frame(
            self.root,
            bg="#0f172a"
        )

        filters.pack(fill="x", padx=25)

        tk.Label(
            filters,
            text="Search:",
            bg="#0f172a",
            fg="white"
        ).pack(side="left", padx=5)

        search_box = ttk.Entry(
            filters,
            textvariable=self.search,
            width=35
        )

        search_box.pack(
            side="left",
            padx=10
        )

        search_box.bind(
            "<KeyRelease>",
            lambda event: self.refresh()
        )

        language_box = ttk.Combobox(
            filters,
            textvariable=self.language,
            values=["ALL", "ASL", "ISL"],
            state="readonly",
            width=10
        )

        language_box.pack(
            side="left",
            padx=10
        )

        language_box.bind(
            "<<ComboboxSelected>>",
            lambda event: self.refresh()
        )

        ttk.Button(
            filters,
            text="Refresh",
            command=self.refresh
        ).pack(side="left", padx=10)

        table_frame = tk.Frame(
            self.root,
            bg="#0f172a"
        )

        table_frame.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=20
        )

        columns = (
            "id",
            "language",
            "sentence",
            "characters",
            "date"
        )

        self.table = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse"
        )

        headings = {
            "id": "ID",
            "language": "Language",
            "sentence": "Recognized Sentence",
            "characters": "Characters",
            "date": "Date and Time"
        }

        widths = {
            "id": 60,
            "language": 90,
            "sentence": 420,
            "characters": 90,
            "date": 200
        }

        for column in columns:

            self.table.heading(
                column,
                text=headings[column]
            )

            self.table.column(
                column,
                width=widths[column],
                anchor="center"
            )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.table.yview
        )

        self.table.configure(
            yscrollcommand=scrollbar.set
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.table.pack(
            fill="both",
            expand=True
        )

        buttons = tk.Frame(
            self.root,
            bg="#0f172a"
        )

        buttons.pack(pady=10)

        actions = [

            ("Speak Sentence", self.speak),

            ("Copy Sentence", self.copy_sentence),

            ("Delete Selected", self.delete),

            ("Export CSV", self.export),

            ("Close", self.close)

        ]

        for title, command in actions:

            ttk.Button(
                buttons,
                text=title,
                command=command
            ).pack(
                side="left",
                padx=6
            )

        tk.Label(
            self.root,
            textvariable=self.status,
            font=("Segoe UI", 11),
            bg="#0f172a",
            fg="#4ade80"
        ).pack(pady=15)

    def refresh(self):

        for item in self.table.get_children():

            self.table.delete(item)

        language = self.language.get()

        records = self.database.get_sentences(
            language=None if language == "ALL"
            else language,
            limit=1000
        )

        keyword = self.search.get().strip().lower()

        self.records = []

        for record in records:

            sentence = record["sentence"]

            if keyword not in sentence.lower():

                continue

            self.records.append(record)

            self.table.insert(
                "",
                "end",
                values=(
                    record["id"],
                    record["language"],
                    sentence,
                    record["characters"],
                    record["created_at"]
                )
            )

        self.status.set(
            f"Showing {len(self.records)} records"
        )

    def selected_record(self):

        selection = self.table.selection()

        if not selection:

            messagebox.showwarning(
                "Select Record",
                "Please select a sentence first."
            )

            return None

        values = self.table.item(
            selection[0],
            "values"
        )

        return next(
            (
                record for record in self.records
                if str(record["id"]) == str(values[0])
            ),
            None
        )

    def speak(self):

        record = self.selected_record()

        if record:

            queued = self.speech.speak(
                record["sentence"]
            )

            self.status.set(
                "Speaking selected sentence"
                if queued
                else "Speech engine unavailable"
            )

    def copy_sentence(self):

        record = self.selected_record()

        if record:

            self.root.clipboard_clear()

            self.root.clipboard_append(
                record["sentence"]
            )

            self.status.set(
                "Sentence copied successfully"
            )

    def delete(self):

        record = self.selected_record()

        if not record:

            return

        confirmed = messagebox.askyesno(
            "Delete Record",
            "Delete this sentence permanently?"
        )

        if confirmed:

            self.database.delete_sentence(
                int(record["id"])
            )

            self.refresh()

            self.status.set("Delete request completed")

    def export(self):

        if not self.records:

            messagebox.showwarning(
                "No Records",
                "There are no records to export."
            )

            return

        filename = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile="signbridge_history.csv",
            filetypes=[("CSV Files", "*.csv")]
        )

        if not filename:

            return

        try:

            with open(
                filename,
                "w",
                newline="",
                encoding="utf-8-sig"
            ) as file:

                writer = csv.writer(file)

                writer.writerow([
                    "ID",
                    "Language",
                    "Sentence",
                    "Characters",
                    "Date"
                ])

                for record in self.records:

                    sentence = record["sentence"]

                    # Prevent spreadsheet formula injection.
                    if sentence.lstrip().startswith(
                        ("=", "+", "-", "@")
                    ):
                        sentence = "'" + sentence

                    writer.writerow([
                        record["id"],
                        record["language"],
                        sentence,
                        record["characters"],
                        record["created_at"]
                    ])

            self.status.set(
                "History exported successfully"
            )

        except OSError as error:

            messagebox.showerror(
                "Export Error",
                str(error)
            )

    def close(self):

        self.speech.close()

        self.root.destroy()


if __name__ == "__main__":

    root = tk.Tk()

    app = HistoryDashboard(root)

    root.mainloop()

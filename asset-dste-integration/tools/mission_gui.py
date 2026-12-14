"""Small no-command-line launcher for the DSTE-to-ASSET pipeline."""

from __future__ import annotations

import os
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import sys
from pathlib import Path as _P

sys.path.insert(0, str(_P(__file__).resolve().parents[1]))
from dste_asset_cli import main as cli_main
from mission_runner import run_mission


class MissionGui:
    def __init__(self, root):
        self.root = root
        self.root.title("DSTE to ASSET Mission Runner")
        self.root.geometry("900x610")
        self.root.minsize(760, 520)
        self.colors = {
            "crimson": "#9E1B32",
            "black": "#171717",
            "gray": "#666666",
            "light_gray": "#F2F2F2",
            "white": "#FFFFFF",
        }
        self.root.configure(bg=self.colors["light_gray"])
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("App.TFrame", background=self.colors["light_gray"])
        style.configure("Card.TFrame", background=self.colors["white"])
        style.configure("Section.TLabel", background=self.colors["white"], foreground=self.colors["black"],
                        font=("Segoe UI", 11, "bold"))
        style.configure("Field.TLabel", background=self.colors["white"], foreground=self.colors["gray"],
                        font=("Segoe UI", 9, "bold"))
        style.configure("Status.TLabel", background=self.colors["white"], foreground=self.colors["black"],
                        font=("Segoe UI", 10))
        style.configure("Title.TLabel", background=self.colors["black"], foreground="white",
                        font=("Segoe UI", 21, "bold"))
        style.configure("Subtitle.TLabel", background=self.colors["black"], foreground="#DDDDDD",
                        font=("Segoe UI", 10))
        self.dste_path = tk.StringVar()
        self.mission_path = tk.StringVar()
        self.output_dir = tk.StringVar(value=str(Path.cwd() / "runs" / "gui_run"))
        self.status = tk.StringVar(value="Choose a DSTE trajectory to begin.")
        self._build()

    def _build(self):
        frame = ttk.Frame(self.root, padding=22, style="App.TFrame")
        frame.pack(fill="both", expand=True)
        header = tk.Frame(frame, bg=self.colors["black"], height=104)
        header.pack(fill="x", pady=(0, 18))
        header.pack_propagate(False)
        tk.Frame(header, bg=self.colors["crimson"], width=8).pack(side="left", fill="y")
        tk.Label(header, text="DSTE  →  ASSET", bg=self.colors["black"], fg="white",
                 font=("Segoe UI", 22, "bold")).pack(anchor="w", padx=24, pady=(20, 0))
        tk.Label(header, text="Mission handoff and optimization workspace",
                 bg=self.colors["black"], fg="#DDDDDD", font=("Segoe UI", 10)).pack(
                     anchor="w", padx=26, pady=(2, 0))

        card = ttk.Frame(frame, padding=18, style="Card.TFrame")
        card.pack(fill="x")
        ttk.Label(card, text="1  Choose inputs", style="Section.TLabel").pack(anchor="w", pady=(0, 10))
        self._path_row(card, "DSTE trajectory", self.dste_path, self.choose_dste)
        self._path_row(card, "Mission file", self.mission_path, self.choose_mission)
        self._path_row(card, "Output folder", self.output_dir, self.choose_output)

        actions = tk.Frame(frame, bg=self.colors["light_gray"])
        actions.pack(fill="x", pady=16)
        self._button(actions, "Create mission", self.create_mission, self.colors["black"]).pack(side="left", padx=(0, 8))
        self._button(actions, "Dry run", lambda: self.start_run(True), self.colors["gray"]).pack(side="left", padx=8)
        self._button(actions, "Run mission", lambda: self.start_run(False), self.colors["crimson"]).pack(side="left", padx=8)
        self._button(actions, "Open output", self.open_output, self.colors["gray"]).pack(side="right")

        status_card = ttk.Frame(frame, padding=14, style="Card.TFrame")
        status_card.pack(fill="both", expand=True)
        ttk.Label(status_card, text="Run status", style="Section.TLabel").pack(anchor="w")
        ttk.Label(status_card, textvariable=self.status, style="Status.TLabel",
                  wraplength=820).pack(anchor="w", pady=(5, 8))
        self.log = tk.Text(status_card, height=8, state="disabled", relief="flat",
                           bg="#FAFAFA", fg=self.colors["black"], font=("Consolas", 9),
                           padx=10, pady=8)
        self.log.pack(fill="both", expand=True)

    def _path_row(self, parent, label, variable, callback):
        row = ttk.Frame(parent, style="Card.TFrame")
        row.pack(fill="x", pady=5)
        ttk.Label(row, text=label, width=18, style="Field.TLabel").pack(side="left")
        ttk.Entry(row, textvariable=variable, font=("Segoe UI", 10)).pack(
            side="left", fill="x", expand=True, ipady=4
        )
        self._button(row, "Browse", callback, self.colors["black"]).pack(side="left", padx=(8, 0))

    def _button(self, parent, text, command, color):
        return tk.Button(parent, text=text, command=command, bg=color, fg="white",
                         activebackground=self.colors["crimson"], activeforeground="white",
                         relief="flat", borderwidth=0, padx=14, pady=8,
                         font=("Segoe UI", 9, "bold"), cursor="hand2")

    def choose_dste(self):
        path = filedialog.askopenfilename(
            title="Select DSTE trajectory",
            filetypes=[("DSTE trajectory", "*.txt *.dste"), ("All files", "*.*")],
        )
        if path:
            self.dste_path.set(path)
            if not self.mission_path.get():
                self.mission_path.set(str(Path(path).with_name("mission_from_dste.yaml")))
            if "gui_run" in self.output_dir.get():
                self.output_dir.set(str(Path(path).parent / "runs" / "gui_run"))

    def choose_mission(self):
        path = filedialog.askopenfilename(
            title="Select mission file",
            filetypes=[("Mission files", "*.json *.yaml *.yml"), ("All files", "*.*")],
        )
        if path:
            self.mission_path.set(path)

    def choose_output(self):
        path = filedialog.askdirectory(title="Select output folder")
        if path:
            self.output_dir.set(path)

    def create_mission(self):
        if not self.dste_path.get():
            messagebox.showerror("Missing input", "Select a DSTE trajectory first.")
            return
        try:
            cli_main(["init-from-dste", self.dste_path.get(), "--output", self.mission_path.get()])
            self.status.set("Mission created. Edit the target/objective if needed, then run it.")
            self.write_log(f"Created {self.mission_path.get()}")
        except Exception as exc:
            messagebox.showerror("Mission creation failed", str(exc))

    def start_run(self, dry_run):
        if not self.mission_path.get():
            messagebox.showerror("Missing mission", "Create or select a mission file first.")
            return
        self.status.set("Running..." if not dry_run else "Checking mission...")
        threading.Thread(target=self._run, args=(dry_run,), daemon=True).start()

    def _run(self, dry_run):
        try:
            report = run_mission(
                self.mission_path.get(),
                output_dir=self.output_dir.get(),
                dry_run=dry_run,
            )
            self.root.after(0, lambda: self.status.set("Complete. See the output folder."))
            self.root.after(0, lambda: self.write_log(str(report)))
        except Exception as exc:
            self.root.after(0, lambda: self.status.set("Run failed."))
            self.root.after(0, lambda: messagebox.showerror("Mission failed", str(exc)))

    def open_output(self):
        path = Path(self.output_dir.get())
        path.mkdir(parents=True, exist_ok=True)
        if hasattr(os, "startfile"):
            os.startfile(path)
        else:
            messagebox.showinfo("Output folder", str(path))

    def write_log(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.configure(state="disabled")


if __name__ == "__main__":
    root = tk.Tk()
    MissionGui(root)
    root.mainloop()

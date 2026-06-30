import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, scrolledtext

from app_config import config
from .agents import JerryAssistant


class JerryUI:
    def __init__(self, assistant: JerryAssistant) -> None:
        self.assistant = assistant
        self.assistant.confirm_callback = self.confirm_action
        self.root = tk.Tk()
        an = config.assistant_name
        self.root.title(f"{an} AI Desktop Assistant")
        self.root.geometry("760x520")
        self.root.resizable(False, False)
        self._build_ui()

    def _build_ui(self) -> None:
        frame = tk.Frame(self.root, padx=12, pady=12)
        frame.pack(fill=tk.BOTH, expand=True)

        self.status_label = tk.Label(frame, text="Status: Idle", anchor="w")
        self.status_label.pack(fill=tk.X, pady=(0, 8))

        self.log_area = scrolledtext.ScrolledText(frame, wrap=tk.WORD, height=20, state=tk.DISABLED)
        self.log_area.pack(fill=tk.BOTH, expand=True)

        command_frame = tk.Frame(frame)
        command_frame.pack(fill=tk.X, pady=(8, 0))

        self.command_entry = tk.Entry(command_frame, width=72)
        self.command_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.command_entry.bind("<Return>", self._on_submit)

        send_button = tk.Button(command_frame, text="Send", width=10, command=self._on_submit)
        send_button.pack(side=tk.RIGHT, padx=(8, 0))

        control_frame = tk.Frame(frame)
        control_frame.pack(fill=tk.X, pady=(8, 0))

        self.voice_button = tk.Button(control_frame, text="Voice Input", width=12, command=self._on_listen)
        self.voice_button.pack(side=tk.LEFT)

        clear_button = tk.Button(control_frame, text="Clear Log", width=12, command=self._clear_log)
        clear_button.pack(side=tk.LEFT, padx=(8, 0))

        an = config.assistant_name
        self._log_text(f"{an} is ready. Type a command or use Voice Input.")

    def _log_text(self, message: str) -> None:
        self.log_area.configure(state=tk.NORMAL)
        self.log_area.insert(tk.END, message + "\n")
        self.log_area.configure(state=tk.DISABLED)
        self.log_area.see(tk.END)

    def _set_status(self, status: str) -> None:
        self.status_label.config(text=f"Status: {status}")

    def _clear_log(self) -> None:
        self.log_area.configure(state=tk.NORMAL)
        self.log_area.delete("1.0", tk.END)
        self.log_area.configure(state=tk.DISABLED)

    def confirm_action(self, prompt: str) -> bool:
        return messagebox.askyesno("Confirm Action", prompt)

    def _on_submit(self, event=None) -> None:
        command = self.command_entry.get().strip()
        if not command:
            return
        self.command_entry.delete(0, tk.END)
        self._log_text(f"> {command}")
        threading.Thread(target=self._run_command, args=(command,), daemon=True).start()

    def _on_listen(self) -> None:
        self._set_status("Listening")
        self._log_text("Listening for voice input...")
        threading.Thread(target=self._listen_command, daemon=True).start()

    def _listen_command(self) -> None:
        try:
            recognized = self.assistant.listen_voice()
            if recognized:
                self.command_entry.delete(0, tk.END)
                self.command_entry.insert(0, recognized)
                self._log_text(f"Voice recognized: {recognized}")
            else:
                self._log_text("No voice input was recognized.")
        except Exception as exc:
            self._log_text(f"Voice input error: {exc}")
        finally:
            self._set_status("Idle")

    def _run_command(self, command: str) -> None:
        self._set_status("Executing")
        result = self.assistant.handle_command(command)
        self._log_text(f"{config.assistant_name}: {result}")
        self._set_status("Idle")

    def start(self) -> None:
        self.root.mainloop()

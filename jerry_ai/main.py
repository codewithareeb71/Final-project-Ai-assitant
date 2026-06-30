import sys
from pathlib import Path

from app_config import config
from .agents import JerryAssistant


def _get_project_root() -> Path:
    return Path(__file__).resolve().parent


def _run_cli(assistant: JerryAssistant) -> None:
    assistant_name = assistant.memory.recall("assistant_name", config.assistant_name)
    user_name = assistant.memory.recall("user_name", "User")
    print(f"{assistant_name} Desktop Assistant")
    print(f"Hello, {user_name}. Type a command, or enter 'help' for examples.")
    while True:
        try:
            command = input("Command: ").strip()
        except (EOFError, KeyboardInterrupt):
            print(f"\nExiting {assistant_name}.")
            return
        if not command:
            continue
        lower = command.lower()
        if lower in {"exit", "quit", "close"}:
            print("Goodbye.")
            return
        if lower in {"help", "commands", "options"}:
            an = assistant_name.lower()
            print(
                "Available commands:\n"
                "  System Control:\n"
                f"    - {an} open chrome\n"
                f"    - {an} shutdown pc\n"
                f"    - {an} restart pc\n"
                f"    - {an} lock pc\n"
                f"    - {an} sleep pc\n"
                f"    - {an} logoff\n"
                f"    - {an} check windows updates\n"
                f"    - {an} show system status\n"
                "  File Management:\n"
                f"    - {an} create file test on desktop\n"
                f"    - {an} read file test.txt\n"
                f"    - {an} list files on desktop\n"
                f"    - {an} find files named document\n"
                f"    - {an} delete file old.txt\n"
                f"    - {an} clean temp files\n"
                "  WhatsApp:\n"
                f"    - {an} send message to Areeb saying hello\n"
                "  Help:\n"
                "    - help | exit"
            )
            continue
        result = assistant.handle_command(command)
        print(result)


def run_jerry() -> None:
    root = _get_project_root()
    memory_path = root / "memory.json"
    contacts_path = root / "whatsapp_contacts.json"
    assistant = JerryAssistant(memory_path=memory_path, contacts_path=contacts_path)
    try:
        from .ui import JerryUI

        ui = JerryUI(assistant)
        ui.start()
        return
    except Exception as exc:
        print(f"GUI unavailable or failed to start: {exc}")
        print("Falling back to command-line mode.")
    _run_cli(assistant)


if __name__ == "__main__":
    run_jerry()

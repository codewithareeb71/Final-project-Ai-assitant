import ctypes
import fnmatch
import glob
import os
import platform
import shutil
import subprocess
import tempfile
import time
import webbrowser
from pathlib import Path
from typing import List, Optional

WINDOWS = platform.system() == "Windows"
HOME = Path.home()


def normalize_path(path_text: str) -> Path:
    if not path_text:
        return Path.cwd()
    path_text = path_text.strip().strip('"').strip("'")
    path_text = os.path.expandvars(path_text)
    path_text = os.path.expanduser(path_text)
    lower = path_text.lower()
    if lower in {"desktop", "my desktop"}:
        return HOME / "Desktop"
    if lower in {"documents", "my documents"}:
        return HOME / "Documents"
    if lower in {"downloads", "my downloads"}:
        return HOME / "Downloads"
    if lower in {"pictures", "my pictures"}:
        return HOME / "Pictures"
    if lower in {"music", "my music"}:
        return HOME / "Music"
    if lower in {"videos", "my videos"}:
        return HOME / "Videos"
    if lower in {"home", "user folder"}:
        return HOME
    if lower.startswith("desktop"):
        return HOME / path_text[len("desktop"):].strip("/\\ ")
    return Path(path_text)


def resolve_shared_path(token: str) -> Path:
    token = token.strip().lower()
    if token in {"desktop", "my desktop"}:
        return HOME / "Desktop"
    if token in {"documents", "my documents"}:
        return HOME / "Documents"
    if token in {"downloads", "my downloads"}:
        return HOME / "Downloads"
    if token in {"pictures", "my pictures"}:
        return HOME / "Pictures"
    if token in {"music", "my music"}:
        return HOME / "Music"
    if token in {"videos", "my videos"}:
        return HOME / "Videos"
    if token in {"home", "user folder"}:
        return HOME
    return normalize_path(token)


def ensure_parent_directory(path: Path) -> None:
    if not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)


def create_folder(path: Path) -> str:
    """Create a folder at the given path."""
    try:
        path.mkdir(parents=True, exist_ok=True)
        return f"Created folder at {path}."
    except Exception as exc:
        raise RuntimeError(f"Could not create folder: {exc}") from exc


def copy_file(source: Path, destination: Path) -> str:
    """Copy a file from source to destination."""
    try:
        if not source.exists():
            raise RuntimeError(f"Source file does not exist: {source}")
        if source.is_dir():
            raise RuntimeError(f"Source is a directory, not a file: {source}")
        ensure_parent_directory(destination)
        shutil.copy2(source, destination)
        return f"Copied {source} to {destination}."
    except Exception as exc:
        raise RuntimeError(f"Could not copy file: {exc}") from exc


def rename_path(source: Path, new_name: str) -> str:
    """Rename a file or folder."""
    try:
        if not source.exists():
            raise RuntimeError(f"Path does not exist: {source}")
        destination = source.parent / new_name
        source.rename(destination)
        return f"Renamed {source.name} to {new_name}."
    except Exception as exc:
        raise RuntimeError(f"Could not rename path: {exc}") from exc


def _cmd_start(args: List[str]) -> None:
    subprocess.Popen(["cmd", "/c", "start", "", *args], shell=False)


def open_application(app_name: str) -> str:
    text = app_name.lower().strip()
    if WINDOWS:
        if "chrome" in text or "browser" in text or "google" in text:
            _cmd_start(["chrome"])
            return "Opening Chrome."
        if "code" in text or "vscode" in text or "visual studio" in text:
            _cmd_start(["code"])
            return "Opening VS Code."
        if "notepad" in text or "text editor" in text:
            _cmd_start(["notepad.exe"])
            return "Opening Notepad."
        if "calculator" in text or "calc" in text:
            _cmd_start(["calc.exe"])
            return "Opening Calculator."
        if "paint" in text:
            _cmd_start(["mspaint.exe"])
            return "Opening Paint."
        if "explorer" in text or "file manager" in text or "folder" in text:
            _cmd_start(["explorer.exe"])
            return "Opening File Explorer."
        if "task manager" in text or "taskmgr" in text:
            _cmd_start(["taskmgr.exe"])
            return "Opening Task Manager."
        if "settings" in text or "windows settings" in text:
            _cmd_start(["ms-settings:"])
            return "Opening Windows Settings."
        if "firefox" in text or "mozilla" in text:
            _cmd_start(["firefox.exe"])
            return "Opening Firefox."
        if "edge" in text or "microsoft edge" in text:
            _cmd_start(["msedge.exe"])
            return "Opening Microsoft Edge."
        if "whatsapp" in text:
            try:
                _cmd_start(["whatsapp:"])
                return "Opening WhatsApp Desktop."
            except Exception:
                pass
            webbrowser.open("https://web.whatsapp.com")
            return "Opening WhatsApp Web."
        if "telegram" in text:
            try:
                _cmd_start(["telegram"])
                return "Opening Telegram."
            except Exception:
                return "Opening Telegram Web client."
        if "spotify" in text or "music" in text:
            try:
                _cmd_start(["spotify"])
                return "Opening Spotify."
            except Exception:
                return "Could not open Spotify."
        if "discord" in text:
            try:
                _cmd_start(["discord"])
                return "Opening Discord."
            except Exception:
                return "Could not open Discord."
        if "vlc" in text or "video player" in text or "media player" in text:
            try:
                _cmd_start(["vlc"])
                return "Opening VLC Media Player."
            except Exception:
                try:
                    _cmd_start(["wmplayer.exe"])
                    return "Opening Windows Media Player."
                except Exception:
                    return "Could not open a media player."
        if "powershell" in text or "terminal" in text or "cmd" in text or "command prompt" in text:
            _cmd_start(["powershell"])
            return "Opening PowerShell."
    raise RuntimeError(f"Unable to open application: {app_name}")



def open_url(url: str) -> None:
    webbrowser.open(url)


def _is_safe_path(path: Path) -> bool:
    try:
        resolved = path.resolve()
        return resolved == HOME or resolved.is_relative_to(HOME)
    except Exception:
        return False


def shutdown_pc(delay_seconds: int = 0) -> str:
    if not WINDOWS:
        raise RuntimeError("Shutdown is supported only on Windows.")
    subprocess.run(["shutdown", "/s", "/t", str(max(delay_seconds, 0))], check=True)
    return f"Shutdown scheduled in {delay_seconds} seconds." if delay_seconds else "Shutdown initiated."


def restart_pc(delay_seconds: int = 0) -> str:
    if not WINDOWS:
        raise RuntimeError("Restart is supported only on Windows.")
    subprocess.run(["shutdown", "/r", "/t", str(max(delay_seconds, 0))], check=True)
    return f"Restart scheduled in {delay_seconds} seconds." if delay_seconds else "Restart initiated."


def lock_pc() -> str:
    if not WINDOWS:
        raise RuntimeError("Locking PC is supported only on Windows.")
    ctypes.windll.user32.LockWorkStation()
    return "PC lock command sent."


def sleep_pc() -> str:
    if not WINDOWS:
        raise RuntimeError("Sleep mode is supported only on Windows.")
    try:
        # Try the Windows power API first, then fall back to PowerShell + rundll32.
        try:
            powrprof = ctypes.WinDLL("PowrProf.dll")
            if hasattr(powrprof, "SetSuspendState"):
                result = powrprof.SetSuspendState(False, True, False)
                if result:
                    return "PC entered sleep mode."
        except Exception:
            pass

        subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Add-Type -AssemblyName System.Windows.Forms; Start-Sleep -Milliseconds 500; rundll32.exe powrprof.dll,SetSuspendState 0,1,0"],
            check=False,
        )
        return "PC entered sleep mode."
    except Exception as exc:
        raise RuntimeError(f"Could not enter sleep mode: {exc}") from exc


def logoff_user() -> str:
    if not WINDOWS:
        raise RuntimeError("Logoff is supported only on Windows.")
    try:
        subprocess.run(["logoff"], check=True)
        return "User logoff initiated."
    except Exception as exc:
        raise RuntimeError(f"Could not initiate logoff: {exc}") from exc


def check_windows_updates() -> str:
    if not WINDOWS:
        return "Windows update checks are available only on Windows."
    command = [
        "powershell",
        "-NoProfile",
        "-Command",
        "$updates = Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 3; if ($updates) { $updates | Format-Table -AutoSize } else { 'No installed updates found.' }"
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=20)
    if result.returncode == 0:
        return result.stdout.strip() or "No update information available."
    raise RuntimeError(result.stderr.strip() or "Unable to check Windows updates.")


def get_system_status() -> str:
    try:
        import psutil
    except ImportError as exc:
        raise RuntimeError("psutil is required for system status.") from exc
    cpu = psutil.cpu_percent(interval=1)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage(HOME)
    health = "Good"
    if cpu >= 85 or mem.percent >= 90 or disk.percent >= 90:
        health = "Warning: high usage"
    if cpu >= 95 or mem.percent >= 95 or disk.percent >= 95:
        health = "Critical: immediate attention needed"
    return (
        f"CPU Usage: {cpu:.1f}%\n"
        f"Memory Usage: {mem.percent:.1f}% ({mem.used // (1024**2)} MB used of {mem.total // (1024**2)} MB)\n"
        f"Disk Usage: {disk.percent:.1f}% ({disk.used // (1024**3)} GB used of {disk.total // (1024**3)} GB)\n"
        f"System Health: {health}"
    )


def list_directory(path: Path, show_hidden: bool = False) -> str:
    if not path.exists():
        return f"Path not found: {path}"
    if not path.is_dir():
        return f"Not a directory: {path}"
    try:
        items = []
        for item in sorted(path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
            if not show_hidden and item.name.startswith("."):
                continue
            if item.is_dir():
                items.append(f"📁 {item.name}/")
            else:
                size = item.stat().st_size
                items.append(f"📄 {item.name} ({size // 1024} KB)")
        return f"Contents of {path}:\n" + "\n".join(items) if items else f"Directory is empty: {path}"
    except Exception as exc:
        return f"Unable to list directory: {exc}"


def find_files(base: Path, name: Optional[str] = None, extension: Optional[str] = None, max_results: int = 25) -> List[Path]:
    if not base.exists() or not base.is_dir():
        return []
    name = name.lower().strip() if name else None
    extension = extension.lower().lstrip(".") if extension else None
    results: List[Path] = []
    for path in base.rglob("*"):
        if not path.is_file():
            continue
        filename = path.name.lower()
        if name and extension:
            if name not in filename or not filename.endswith(f".{extension}"):
                continue
        elif name:
            if name not in filename:
                continue
        elif extension:
            if not filename.endswith(f".{extension}"):
                continue
        results.append(path)
        if len(results) >= max_results:
            break
    return results


def clean_temp_files(max_age_hours: int = 1) -> str:
    try:
        temp_dir = Path(os.getenv("TEMP", tempfile.gettempdir()))
        if not temp_dir.exists() or not _is_safe_path(temp_dir):
            return "Unable to clean temporary files safely."

        now = time.time()
        min_age = max_age_hours * 3600
        deleted = 0

        for item in temp_dir.iterdir():
            if not item.exists():
                continue
            try:
                age = now - item.stat().st_mtime
                if age < min_age:
                    continue
                if item.is_dir():
                    shutil.rmtree(item, ignore_errors=False)
                else:
                    item.unlink()
                deleted += 1
            except PermissionError:
                continue
            except Exception:
                continue

        return f"Cleaned {deleted} temporary files and folders from {temp_dir}."
    except Exception as exc:
        return f"Failed to clean temporary files: {exc}"


def format_seconds(seconds: int) -> str:
    if seconds <= 0:
        return "0 seconds"
    minutes, secs = divmod(seconds, 60)
    if minutes:
        return f"{minutes} minute(s) and {secs} second(s)"
    return f"{secs} second(s)"

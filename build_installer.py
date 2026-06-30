"""
Build & Installer Generator
"""
import os
import sys
import shutil
import subprocess
import hashlib
import json
import datetime
from pathlib import Path
from app_config import config


BASE_DIR = Path(__file__).resolve().parent
DIST_DIR = BASE_DIR / "dist"
INSTALLER_DIR = DIST_DIR / "Installer"


def build_pyinstaller():
    print("[Build] Running PyInstaller...")
    # Clean previous build
    for p in [DIST_DIR / "JerryAI", BASE_DIR / "build"]:
        if p.exists():
            shutil.rmtree(str(p))
    subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--noconfirm", str(BASE_DIR / "JerryAI.spec")],
        check=True, cwd=str(BASE_DIR)
    )
    print("[Build] PyInstaller complete.")


def generate_inno_script():
    print("[Installer] Generating Inno Setup script...")
    INSTALLER_DIR.mkdir(parents=True, exist_ok=True)
    app_dir = DIST_DIR / "JerryAI"
    if not app_dir.exists():
        print(f"[Error] App directory not found: {app_dir}")
        return None
    assistant_name = config.assistant_name
    script = f"""
[Setup]
AppName={assistant_name} AI Assistant
AppVersion=1.0.0
AppPublisher={assistant_name} AI
DefaultDirName={{autopf}}\\{assistant_name} AI
DefaultGroupName={assistant_name} AI
UninstallDisplayIcon={{app}}\\JerryAI.exe
OutputDir={INSTALLER_DIR}
OutputBaseFilename=JerryAI_Setup_v1.0.0
PrivilegesRequired=admin
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Files]
Source: "{app_dir}\\*"; DestDir: "{{app}}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{{group}}\\{assistant_name} AI Assistant"; Filename: "{{app}}\\JerryAI.exe"; WorkingDir: "{{app}}"
Name: "{{commondesktop}}\\{assistant_name} AI Assistant"; Filename: "{{app}}\\JerryAI.exe"; Tasks: desktopicon; WorkingDir: "{{app}}"

[Run]
Filename: "{{app}}\\JerryAI.exe"; Description: "Launch {assistant_name} AI Assistant"; Flags: postinstall nowait skipifsilent
"""
    inno_path = INSTALLER_DIR / "JerryAI_Setup.iss"
    inno_path.write_text(script.strip(), encoding="utf-8")
    print(f"[Installer] Script saved: {inno_path}")
    return inno_path


def compile_installer(inno_script):
    candidates = [
        shutil.which("iscc"),
        r"C:\Program Files\Inno Setup 6\ISCC.exe",
        r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    ]
    compiler = None
    for c in candidates:
        if c and os.path.exists(c):
            compiler = c
            break
    if not compiler:
        print("[Installer] Inno Setup not found. Install from https://jrsoftware.org")
        print(f"[Installer] Script ready at: {inno_script}")
        return
    print(f"[Installer] Compiling with: {compiler}")
    subprocess.run([compiler, str(inno_script)], check=True)
    # Find output
    for f in INSTALLER_DIR.glob("*.exe"):
        if "Setup" in f.name:
            print(f"[Installer] Done: {f} ({f.stat().st_size / 1e6:.1f} MB)")


def build_appcast():
    app_path = DIST_DIR / "JerryAI" / "JerryAI.exe"
    if not app_path.exists():
        return
    data = app_path.read_bytes()
    appcast = {
        "version": "1.0.0", "build": "1000",
        "date": datetime.datetime.utcnow().isoformat() + "Z",
        "size": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "url": "https://jerry-ai.example.com/downloads/JerryAI_Setup_v1.0.0.exe",
        "releaseNotes": "Initial release."
    }
    (INSTALLER_DIR / "appcast.json").write_text(json.dumps(appcast, indent=2), encoding="utf-8")
    print(f"[Update] Appcast saved")


def main():
    print("=" * 50)
    print(f"  {config.assistant_name} AI Assistant — Build Pipeline")
    print("=" * 50)
    build_pyinstaller()
    script = generate_inno_script()
    if script:
        compile_installer(script)
    build_appcast()
    print("=" * 50)
    print("  Build complete!")
    print(f"  Output: {INSTALLER_DIR}")
    print("=" * 50)


if __name__ == "__main__":
    main()

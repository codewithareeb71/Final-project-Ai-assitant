import subprocess
import sys
from pathlib import Path
from app_config import config

print("=" * 50)
print(f"  {config.assistant_name} AI Assistant — Setup")
print("=" * 50)
print()

print("Installing requirements...")
subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], check=True)

print("Installing Playwright browsers...")
subprocess.run([sys.executable, "-m", "playwright", "install"], check=True)

print()
print("Creating data directories...")
Path("data").mkdir(parents=True, exist_ok=True)
Path("data/chats").mkdir(parents=True, exist_ok=True)

print()
print("=" * 50)
print("  Setup Complete!")
print(f"  Run 'python main.py' to start {config.assistant_name} AI.")
print("=" * 50)

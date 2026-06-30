from app_config import config

__doc__ = f"{config.assistant_name} AI assistant package."
from .main import run_jerry

__all__ = ["run_jerry"]

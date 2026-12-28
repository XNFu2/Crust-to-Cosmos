"""Resolve the user's own vanilla client for static recipe and resource checks."""
import os
from pathlib import Path


def client_jar():
    setting = os.environ.get("CTC_MINECRAFT_CLIENT_JAR")
    if setting:
        path = Path(setting).expanduser()
    else:
        root = Path(__file__).resolve().parents[1]
        path = root.parent.parent / "libraries/com/mojang/minecraft/1.21.1/minecraft-1.21.1-client.jar"
    if not path.is_file():
        raise FileNotFoundError("Set CTC_MINECRAFT_CLIENT_JAR to your Minecraft 1.21.1 client JAR.")
    return path

"""Resolve private paths from the instance's untracked .ctc-local.json.

Exported source trees and isolated Packwiz staging roots need no local file.
"""
import json
from pathlib import Path

if __package__:
    from .pack_version import is_beta
else:
    from pack_version import is_beta


def local(root):
    path = root / ".ctc-local.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text("utf-8-sig"))
    home = Path(data["project"])
    if not home.is_absolute() or not home.is_dir() or home.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Expected a separate project directory in {path}")
    return data


def project(root):
    return Path(local(root).get("project", root)).resolve()


def outputs(root):
    return project(root) / "outputs"


def data_kit(root, version, supplied=None):
    kit = supplied
    if is_beta(version):
        kit = kit or local(root).get("bridgeKit")
        if not kit:
            raise ValueError("Beta requires a local bridgeKit or --bridge-kit")
    elif kit:
        raise ValueError("Only beta versions use --bridge-kit")
    return Path(kit).resolve(strict=True) if kit else None

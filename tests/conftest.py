"""Configuration partagée des tests (chemins et Java 17)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

# PySpark 4 exige Java 17 ou 21. Sur macOS, Homebrew installe le JDK ici.
_CANDIDATS_JAVA = [
    Path("/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home"),
    Path("/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home"),
    Path("/usr/local/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home"),
]
for _java_home in _CANDIDATS_JAVA:
    if _java_home.exists():
        os.environ.setdefault("JAVA_HOME", str(_java_home))
        os.environ["PATH"] = str(_java_home / "bin") + os.pathsep + os.environ.get("PATH", "")
        break

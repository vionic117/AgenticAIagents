"""Local Linux observations. Never execute launcher contents."""
import configparser
import os
from pathlib import Path
import platform
import shutil


def read(path):
    try:
        return path.read_text(errors="replace").strip()
    except OSError:
        return ""


def system():
    try:
        distro = platform.freedesktop_os_release().get("PRETTY_NAME")
    except OSError:
        distro = None
    cpu = next((line.partition(":")[2].strip()
                for line in read(Path("/proc/cpuinfo")).splitlines()
                if line.startswith("model name")), platform.machine())
    ram = next((line.split()[1] for line in read(Path("/proc/meminfo")).splitlines()
                if line.startswith("MemTotal:")), "")
    gpu = [line.partition(":")[2].strip()
           for path in Path("/proc/driver/nvidia/gpus").glob("*/information")
           for line in read(path).splitlines() if line.startswith("Model:")]
    return {
        "OS": distro or platform.system(),
        "Kernel": platform.release(),
        "Desktop": os.getenv("XDG_CURRENT_DESKTOP") or "unknown",
        "Session": os.getenv("XDG_SESSION_TYPE") or "unknown",
        "CPU": cpu,
        "Logical CPUs": os.cpu_count(),
        "RAM": f"{int(ram)/1048576:.1f} GiB" if ram.isdigit() else "unknown",
        "NVIDIA GPU": ", ".join(gpu) or "unknown",
        "Free space on home volume": f"{shutil.disk_usage(Path.home()).free/2**30:.1f} GiB",
    }


def roots():
    home = Path.home() / ".local/share"
    dirs = [os.getenv("XDG_DATA_HOME") or home,
            *(os.getenv("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":"),
            home / "flatpak/exports/share", "/var/lib/flatpak/exports/share"]
    return [Path(d) / "applications" for d in dict.fromkeys(dirs) if Path(d).is_absolute()]


def applications(directories=None):
    seen, names = set(), set()
    for folder in roots() if directories is None else directories:
        for path in folder.rglob("*.desktop"):
            key = str(path.relative_to(folder)).replace("/", "-")
            if key in seen:
                continue
            seen.add(key)
            parser = configparser.ConfigParser(interpolation=None, strict=False)
            parser.optionxform = str
            try:
                parser.read_string(read(path))
                entry = parser["Desktop Entry"]
                if entry.get("Type") != "Application":
                    continue
                if any(entry.getboolean(k, fallback=False) for k in ("Hidden", "NoDisplay")):
                    continue
                if entry.get("Name"):
                    names.add(entry["Name"])
            except (KeyError, ValueError, configparser.Error):
                continue
    return names


def processes():
    names = set()
    for path in Path("/proc").glob("[0-9]*/comm"):
        try:
            if path.stat().st_uid == os.getuid():
                names.add(read(path))
        except OSError:
            continue
    return names - {""}


def development():
    candidates = "python3 pip pip3 git gcc g++ cmake java javac mvn node npm cargo arduino-cli code pycharm"
    return {name for name in candidates.split() if shutil.which(name)}

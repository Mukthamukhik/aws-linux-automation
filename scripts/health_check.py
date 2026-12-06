#!/usr/bin/env python3
"""Simple Linux health check.

Checks disk usage, memory usage, CPU load and whether key services are running.
Prints one JSON line per run so the output is easy to read, search and graph.

Exit codes: 0 = OK, 1 = WARN, 2 = CRIT
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone

WARN_DISK, CRIT_DISK = 80.0, 90.0
WARN_MEM, CRIT_MEM = 80.0, 90.0
WARN_LOAD, CRIT_LOAD = 1.0, 2.0  # load average per CPU core

LEVELS = ["OK", "WARN", "CRIT"]


def parse_meminfo(text):
    """Return memory used (percent) from the text of /proc/meminfo."""
    values = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, rest = line.split(":", 1)
        parts = rest.split()
        if parts:
            values[key.strip()] = int(parts[0])
    total = values["MemTotal"]
    available = values["MemAvailable"]
    return (total - available) / total * 100


def get_mem_percent(path="/proc/meminfo"):
    with open(path, encoding="utf-8") as handle:
        return parse_meminfo(handle.read())


def get_disk_percent(path="/"):
    usage = shutil.disk_usage(path)
    return usage.used / usage.total * 100


def get_load_per_core():
    return os.getloadavg()[0] / (os.cpu_count() or 1)


def service_active(name):
    """Return True if the systemd service is running."""
    result = subprocess.run(
        ["systemctl", "is-active", "--quiet", name], check=False
    )
    return result.returncode == 0


def level(value, warn, crit):
    if value >= crit:
        return "CRIT"
    if value >= warn:
        return "WARN"
    return "OK"


def overall(levels):
    """Return the worst level in the list."""
    return max(levels, key=LEVELS.index)


def run_checks(services):
    disk = get_disk_percent("/")
    mem = get_mem_percent()
    load = get_load_per_core()

    levels = [
        level(disk, WARN_DISK, CRIT_DISK),
        level(mem, WARN_MEM, CRIT_MEM),
        level(load, WARN_LOAD, CRIT_LOAD),
    ]

    service_status = {}
    for name in services:
        is_up = service_active(name)
        service_status[name] = "running" if is_up else "down"
        levels.append("OK" if is_up else "CRIT")

    return {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "host": os.uname().nodename,
        "disk_percent": round(disk, 1),
        "memory_percent": round(mem, 1),
        "load_per_core": round(load, 2),
        "services": service_status,
        "status": overall(levels),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Linux health check")
    parser.add_argument(
        "--services",
        nargs="*",
        default=[],
        help="systemd services that must be running, for example nginx",
    )
    args = parser.parse_args(argv)

    report = run_checks(args.services)
    print(json.dumps(report))
    return LEVELS.index(report["status"])


if __name__ == "__main__":
    sys.exit(main())

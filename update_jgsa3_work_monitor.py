#!/usr/bin/env python3
"""Compatibility entrypoint for the verified JGSA 3.0 Work Monitor updater.

Old/Pre-Abhiyan work must come only from the official JGSA 3.0 Works page.
This entrypoint deliberately delegates to scripts_local/update_jgsa3_work_monitor.py
and must never infer Old Work from generic MIS water-work names or non-/YD/ codes.
"""
from pathlib import Path
import runpy

SCRIPT = Path(__file__).resolve().parent / "scripts_local" / "update_jgsa3_work_monitor.py"
if not SCRIPT.is_file():
    raise RuntimeError("Verified JGSA 3.0 Work Monitor updater is unavailable")
runpy.run_path(str(SCRIPT), run_name="__main__")

#!/usr/bin/env python3
"""Renders every 3D sprite, then runs every check.

    python3.11 Source/Art/riimba3d_all.py      # from the repo root; needs bpy and Pillow

Stops at the first failure, so a model that breaks a contract with the C# never sits in the
textures unnoticed.
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

STEPS = [
    "riimba3d_drone.py",
    "riimba3d_station.py",
    "riimba3d_facilities.py",
    "riimba3d_chute.py",
    "riimba_chute.py",
    "verify_bays.py",
    "verify_brush.py",
    "make_about_art.py",
]


def main():
    for step in STEPS:
        print(f"== {step}", flush=True)
        result = subprocess.run([sys.executable, os.path.join(HERE, step)],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        # Blender's render progress is noise here; keep what the scripts themselves print.
        for line in result.stdout.splitlines():
            if not line.startswith(("Fra:", "Saved:", " Time:", "Blender quit")) and "| S" not in line:
                print(f"   {line}")
        if result.returncode != 0:
            print(f"FAILED at {step}")
            return result.returncode
    print("all sprites rendered and every check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())

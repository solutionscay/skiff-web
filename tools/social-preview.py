#!/usr/bin/env python3
"""Render tools/social-preview.html to social-preview.png (1280x640) with
headless Chrome. The picture and the fonts are local files under assets/home/,
so it needs no network.

    python3 tools/social-preview.py

After a change, bump ?v= on og:image in tools/build.py and run build.py."""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "social-preview.html")
OUT = os.path.join(ROOT, "social-preview.png")

chrome = next((c for c in ("google-chrome", "chromium", "chromium-browser", "chrome") if shutil.which(c)), None)
if not chrome:
    sys.exit("no Chrome or Chromium on PATH")
subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                "--window-size=1280,640", "--virtual-time-budget=10000", "--force-device-scale-factor=1",
                "--screenshot=" + OUT, "file://" + SRC], check=True, stderr=subprocess.DEVNULL)
# The photo makes a large PNG: pngquant, if present, brings it well under 1 MB.
if shutil.which("pngquant"):
    subprocess.run(["pngquant", "--quality", "60-95", "--speed", "1", "--force", "--output", OUT, OUT], check=True)
print("wrote: social-preview.png")

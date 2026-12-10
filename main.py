#!/usr/bin/env python3
"""Astral Age Sprint entrypoint (make.fun program/v1).

The judge sees a sheet of 8 stills from video.mp4 (keyframes.jpg, made
with the exact ffmpeg commands in RULES.txt). This program copies that
sheet to the output path and prints the path. Standard library only.
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    out = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"),
                       "entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shutil.copyfile(os.path.join(HERE, "keyframes.jpg"), out)
    print(out)


if __name__ == "__main__":
    main()

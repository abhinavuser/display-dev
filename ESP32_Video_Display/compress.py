#!/usr/bin/env python3
"""
compress.py  –  Convert any MP4 video → video.bin for ESP32 OLED player
========================================================================
Reads an MP4, converts every frame to 128×64 monochrome, and packs each
frame as 1024 bytes of raw 1-bit data (1 bit per pixel, MSB-first).

Usage
-----
1. Put your video in the  videos/  folder (or change VIDEO_PATH below).
2. Run:  python compress.py
3. The output  data/video.bin  is automatically placed in the SPIFFS data dir.

Requirements
------------
    pip install opencv-python numpy
"""

import cv2
import numpy as np
from pathlib import Path

# ─────────────────────────────────────────────────────────────
# CONFIGURATION  ← edit these two lines to match your file
# ─────────────────────────────────────────────────────────────
VIDEO_PATH  = Path("./videos/video.mp4")   # <-- your input video
OUTPUT_PATH = Path("./data/video.bin")     # <-- SPIFFS data folder

# Display / frame parameters (must match firmware defines)
TARGET_WIDTH  = 128
TARGET_HEIGHT = 64
THRESHOLD     = 128   # pixels > threshold → white (1), else black (0)
# ─────────────────────────────────────────────────────────────


def extract_and_pack_frames(video_path: Path, output_path: Path) -> tuple[int, int]:
    """
    Extract every frame from *video_path*, resize to TARGET_WIDTH × TARGET_HEIGHT,
    threshold to 1-bit, pack MSB-first, and write the concatenated frames to
    *output_path* as a raw binary file.

    Returns (frame_count, total_bytes).
    """
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise FileNotFoundError(f"Cannot open video: {video_path}")

    fps          = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    print(f"Input : {video_path}")
    print(f"        {total_frames} frames @ {fps:.1f} FPS  ->  "
          f"~{total_frames / fps:.1f}s")
    print(f"Output: {output_path}")
    print(f"Target: {TARGET_WIDTH}x{TARGET_HEIGHT} px, 1 bit/pixel")
    print(f"        {TARGET_WIDTH * TARGET_HEIGHT // 8} bytes/frame")
    print()

    output_data = bytearray()
    frame_count = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # ── Grayscale ──────────────────────────────────────────────────
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) \
               if len(frame.shape) == 3 else frame

        # ── Resize (high-quality area interpolation) ───────────────────
        resized = cv2.resize(gray, (TARGET_WIDTH, TARGET_HEIGHT),
                             interpolation=cv2.INTER_AREA)

        # ── Threshold to binary (0 or 255) ────────────────────────────
        _, binary = cv2.threshold(resized, THRESHOLD, 255, cv2.THRESH_BINARY)

        # ── Pack 8 pixels per byte, MSB first ─────────────────────────
        pixels     = binary.flatten()          # 8192 values (0 or 255)
        frame_bytes = bytearray()
        for i in range(0, len(pixels), 8):
            byte = 0
            for j in range(8):
                if (i + j) < len(pixels) and pixels[i + j] > 127:
                    byte |= (1 << (7 - j))    # MSB = leftmost pixel
            frame_bytes.append(byte)

        output_data.extend(frame_bytes)
        frame_count += 1

        if frame_count % 50 == 0:
            pct = frame_count / total_frames * 100 if total_frames else 0
            print(f"  Processed {frame_count}/{total_frames} frames "
                  f"({pct:.0f}%)  -  {len(output_data):,} bytes so far")

    cap.release()

    # ── Write binary file ──────────────────────────────────────────────
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "wb") as f:
        f.write(output_data)

    bytes_per_frame = len(output_data) // frame_count if frame_count else 0
    print()
    print("=== Done ===")
    print(f"  Frames written : {frame_count}")
    print(f"  Bytes per frame: {bytes_per_frame}")
    print(f"  Total size     : {len(output_data):,} bytes "
          f"({len(output_data) / 1024:.1f} KB)")
    print(f"  SPIFFS usage   : {len(output_data) / 1024:.1f} KB "
          f"/ ~1024 KB available")
    print(f"  Duration       : {frame_count / fps:.1f}s @ {fps:.1f} FPS")
    print()
    print(f"  -> Copy  {output_path}  into your PlatformIO 'data/' folder,")
    print(f"    then use 'Upload Filesystem Image' to flash it to the ESP32.")

    return frame_count, len(output_data)


if __name__ == "__main__":
    if not VIDEO_PATH.exists():
        print(f"[ERROR] Video not found: {VIDEO_PATH}")
        print("  Edit VIDEO_PATH in compress.py to point to your .mp4 file.")
        raise SystemExit(1)

    extract_and_pack_frames(VIDEO_PATH, OUTPUT_PATH)

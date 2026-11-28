#!/usr/bin/env python3
"""Prepare scanned PDF pages for OMR.

Run with the HOMR virtualenv Python (has pypdfium2, Pillow, numpy, OpenCV):

    <venv>/bin/python preprocess.py --pdf IN.pdf --out-dir DIR

Prints one JSON line: {"ok": true, "images": ["/path/page_01.png", ...]}
"""

import argparse
import json
import math
import os
import sys
from pathlib import Path

import cv2
import numpy as np
import pypdfium2 as pdfium

DPI = 300


def deskew(gray):
    """Return the estimated skew angle in degrees (0 if none found)."""
    bw = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    lines = cv2.HoughLinesP(
        bw,
        1,
        np.pi / 1800,
        threshold=180,
        minLineLength=int(gray.shape[1] * 0.25),
        maxLineGap=12,
    )
    angles = []
    if lines is not None:
        for x1, y1, x2, y2 in lines[:, 0, :]:
            angle = math.degrees(math.atan2(y2 - y1, x2 - x1))
            if abs(angle) < 8:
                angles.append(angle)
    if not angles:
        return 0.0
    return float(np.median(angles))


def rotate(gray, angle):
    if abs(angle) < 0.15:
        return gray
    h, w = gray.shape[:2]
    center = (w / 2, h / 2)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    cos = abs(matrix[0, 0])
    sin = abs(matrix[0, 1])
    new_w = int(h * sin + w * cos)
    new_h = int(h * cos + w * sin)
    matrix[0, 2] += new_w / 2 - center[0]
    matrix[1, 2] += new_h / 2 - center[1]
    return cv2.warpAffine(
        gray, matrix, (new_w, new_h), flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT, borderValue=255,
    )


def crop(gray, pad=30):
    mask = gray < 205
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return gray
    y0, y1 = max(0, int(ys.min()) - pad), min(gray.shape[0], int(ys.max()) + pad)
    x0, x1 = max(0, int(xs.min()) - pad), min(gray.shape[1], int(xs.max()) + pad)
    return gray[y0:y1, x0:x1]


def process_page(page, path, mode="flat"):
    bitmap = page.render(scale=DPI / 72.0)
    gray = np.asarray(bitmap.to_pil().convert("L"))

    if mode == "flat":
        # Flatten uneven illumination / shadows from scanning or photography.
        background = cv2.GaussianBlur(gray, (0, 0), 41)
        flat = cv2.divide(gray, background, scale=255)
        flat = cv2.medianBlur(flat, 3)
    else:
        # Light mode: keep the original grayscale values, just deskew/crop.
        flat = gray

    angle = deskew(flat)
    flat = rotate(flat, angle)
    flat = crop(flat)
    cv2.imwrite(str(path), flat)
    return {"path": str(path), "size": [int(flat.shape[1]), int(flat.shape[0])], "skew": round(angle, 2)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--mode", choices=["flat", "light"], default="flat")
    args = parser.parse_args()

    try:
        out_dir = Path(args.out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        doc = pdfium.PdfDocument(args.pdf)
        pages = []
        for i in range(len(doc)):
            path = out_dir / ("page_%02d.png" % (i + 1))
            pages.append(process_page(doc[i], path, args.mode))
        print(json.dumps({"ok": True, "images": [p["path"] for p in pages], "pages": pages}, ensure_ascii=False))
        return 0
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"ok": False, "message": str(exc)}))
        return 1


if __name__ == "__main__":
    sys.exit(main())

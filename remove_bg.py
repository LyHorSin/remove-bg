#!/usr/bin/env python3
import argparse, io, sys, os, re
from typing import Optional, Tuple
from PIL import Image, ImageColor
import numpy as np

from rembg import remove, new_session

def parse_hex_color(s: str) -> Tuple[int,int,int]:
    s = s.strip()
    if not s.startswith("#"):
        raise ValueError("Color must be hex like #RRGGBB")
    rgb = ImageColor.getrgb(s)
    return rgb

def to_rgba(img: Image.Image) -> Image.Image:
    return img.convert("RGBA") if img.mode != "RGBA" else img

def postprocess_alpha(rgba: Image.Image) -> Image.Image:
    """Simple morphological cleanup on alpha channel."""
    arr = np.array(rgba)
    if arr.shape[2] != 4:
        return rgba
    alpha = arr[:,:,3].astype(np.uint8)
    # threshold to binary, then morphological closing and hole removal
    import cv2
    _, bw = cv2.threshold(alpha, 0, 255, cv2.THRESH_BINARY)
    kernel = np.ones((3,3), np.uint8)
    bw = cv2.morphologyEx(bw, cv2.MORPH_CLOSE, kernel, iterations=1)
    # remove small holes
    contours, _ = cv2.findContours(255 - bw, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(bw, contours, -1, color=255, thickness=cv2.FILLED)
    arr[:,:,3] = bw
    return Image.fromarray(arr, mode="RGBA")

def composite_bg(rgba: Image.Image, color: Tuple[int,int,int]) -> Image.Image:
    bg = Image.new("RGBA", rgba.size, color + (255,))
    out = Image.alpha_composite(bg, rgba)
    return out.convert("RGB")

def main():
    ap = argparse.ArgumentParser(description="Remove image background using rembg")
    ap.add_argument("--input", "-i", required=True, help="Input image path")
    ap.add_argument("--output", "-o", required=True, help="Output path (.png for transparency)")
    ap.add_argument("--model", default="u2net", choices=["u2net","u2netp","u2net_human_seg","isnet-general-use","isnet-anime"],
                    help="Segmentation model")
    ap.add_argument("--bg", default=None, help="Hex color #RRGGBB to composite background (default: transparent)")
    ap.add_argument("--jpeg", action="store_true", help="Write JPEG (forces solid background)")
    ap.add_argument("--postprocess", action="store_true", help="Light alpha clean-up")
    args = ap.parse_args()

    # Load image
    im = Image.open(args.input).convert("RGB")

    # Create rembg session (cached)
    session = new_session(args.model)

    # Remove
    buf = io.BytesIO(); im.save(buf, format='PNG'); data_bytes = buf.getvalue()
    out_bytes = remove(data_bytes, session=session)
    out = Image.open(io.BytesIO(out_bytes))
    out = to_rgba(out)

    # Optional postprocess
    if args.postprocess:
        out = postprocess_alpha(out)

    # Composite if requested or if JPEG
    if args.jpeg or args.bg:
        color = parse_hex_color(args.bg) if args.bg else (255,255,255)
        out = composite_bg(out, color)
        fmt = "JPEG"
    else:
        fmt = "PNG"

    # If user provided .png but '--jpeg' true, still honor JPEG
    save_kwargs = {}
    if fmt == "JPEG":
        save_kwargs["quality"] = 95

    out.save(args.output, fmt, **save_kwargs)
    print(f"Saved: {args.output}")

if __name__ == "__main__":
    main()

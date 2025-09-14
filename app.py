from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.responses import StreamingResponse, JSONResponse
from typing import Optional, Tuple
from PIL import Image, ImageColor
import io
import numpy as np

from rembg import remove, new_session

app = FastAPI(title="Background Removal API (rembg)")

def parse_hex_color(s: str) -> Tuple[int,int,int]:
    rgb = ImageColor.getrgb(s)
    return rgb

def to_rgba(img: Image.Image) -> Image.Image:
    return img.convert("RGBA") if img.mode != "RGBA" else img

def postprocess_alpha(rgba: Image.Image) -> Image.Image:
    import cv2
    arr = np.array(rgba)
    if arr.shape[2] != 4:
        return rgba
    alpha = arr[:,:,3].astype(np.uint8)
    _, bw = cv2.threshold(alpha, 0, 255, cv2.THRESH_BINARY)
    kernel = np.ones((3,3), np.uint8)
    bw = cv2.morphologyEx(bw, cv2.MORPH_CLOSE, kernel, iterations=1)
    contours, _ = cv2.findContours(255 - bw, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(bw, contours, -1, color=255, thickness=cv2.FILLED)
    arr[:,:,3] = bw
    return Image.fromarray(arr, mode="RGBA")

def composite_bg(rgba: Image.Image, color: Tuple[int,int,int]) -> Image.Image:
    bg = Image.new("RGBA", rgba.size, color + (255,))
    out = Image.alpha_composite(bg, rgba)
    return out.convert("RGB")

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/v1/remove-bg")
async def remove_bg(
    file: UploadFile = File(...),
    model: str = Query("u2net", enum=["u2net","u2netp","u2net_human_seg","isnet-general-use","isnet-anime"]),
    postprocess: bool = Query(False),
    bg: Optional[str] = Query(None, description="Hex color like #FFFFFF to composite behind the subject"),
    format: str = Query("png", enum=["png","jpeg"]),
):
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty upload")
    try:
        im = Image.open(io.BytesIO(data)).convert("RGB")
    except Exception:
        raise HTTPException(status_code=415, detail="Cannot decode image; send a valid PNG/JPG")

    # Build rembg session (cached by model name)
    try:
        session = new_session(model)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"rembg session error: {e}")

    # Remove background
    try:
        buf_in = io.BytesIO(); im.save(buf_in, format='PNG'); data_bytes = buf_in.getvalue()
        out_bytes = remove(data_bytes, session=session)
        out = Image.open(io.BytesIO(out_bytes))
        out = to_rgba(out)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"rembg processing error: {e}")

    if postprocess:
        try:
            out = postprocess_alpha(out)
        except Exception as e:
            # Don't fail; just continue with raw mask
            pass

    # Composite if requested or output format == jpeg
    if format.lower() == "jpeg" or bg:
        color = parse_hex_color(bg) if bg else (255,255,255)
        out_img = composite_bg(out, color)
        buf = io.BytesIO()
        out_img.save(buf, "JPEG", quality=95)
        buf.seek(0)
        return StreamingResponse(buf, media_type="image/jpeg")
    else:
        buf = io.BytesIO()
        out.save(buf, "PNG")
        buf.seek(0)
        return StreamingResponse(buf, media_type="image/png")

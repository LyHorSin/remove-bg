# Python Background Removal — Final Package

This package gives you **both a CLI and a FastAPI service** for background removal using **rembg** (U^2-Net / IS-Net).

## Install
```bash
python -m venv .venv && source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

> On first run, the model will be downloaded to your cache (~/.u2net or rembg cache). You can prefetch via the script below.

### (Optional) Pre-download models
```bash
python scripts/fetch_models.py  # downloads popular models into your cache
```

## CLI Usage
```bash
python remove_bg.py --input /path/to/in.jpg --output out.png
# Options:
#   --model {u2net,u2netp,u2net_human_seg,isnet-general-use,isnet-anime}
#   --bg "#FFFFFF"     (composite onto a solid background; default = transparent)
#   --jpeg             (write JPEG instead of PNG; background will be solid)
#   --postprocess      (morphological clean + small-hole fill)
```

## API Usage
Run the server:
```bash
uvicorn app:app --reload --port 8000
```

Call the endpoint:
```bash
curl -s -X POST "http://127.0.0.1:8000/v1/remove-bg?model=u2net&postprocess=true"   -F 'file=@"/path/to/in.jpg";type=image/jpeg'   --output out.png
```
- Query params:
  - `model`: u2net (default), u2netp, u2net_human_seg, isnet-general-use, isnet-anime
  - `bg`: hex color like `#FFFFFF` to composite (otherwise transparent PNG)
  - `postprocess`: true/false (default false)
  - `format`: png (default) or jpeg

Health check:
```bash
curl http://127.0.0.1:8000/health
```

## Notes
- Transparent output uses PNG. For JPEG, we composite onto a solid color (default white or `--bg`).
- Post-processing is light (closing + small-hole filling) and may help around hair/edges.

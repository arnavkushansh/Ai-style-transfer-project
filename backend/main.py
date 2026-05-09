"""
FastAPI Backend — AI Style Transfer (FIXED)
Runs on: http://localhost:8000
API docs: http://localhost:8000/docs
"""

import uuid
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse

from ml.engine import engine
from ml.style_library import (
    get_all_styles, get_styles_by_category, get_style_by_id,
    CATEGORIES, initialize_style_library,
)
from ml.utils import image_to_base64

app = FastAPI(title="AI Style Transfer API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

OUTPUTS_DIR     = Path("outputs")
STYLE_IMAGES_DIR = "style_images"
OUTPUTS_DIR.mkdir(exist_ok=True)


@app.on_event("startup")
async def startup():
    print("🚀 Starting AI Style Transfer API v2...")
    initialize_style_library(STYLE_IMAGES_DIR)
    engine.initialize(decoder_path="models/decoder.pth",
                      style_images_dir=STYLE_IMAGES_DIR)
    print("✅ API ready at http://localhost:8000")
    print("📖 Docs at  http://localhost:8000/docs")


@app.get("/")
def root():
    return {
        "message": "AI Style Transfer API v2",
        "total_styles": len(get_all_styles()),
        "docs": "http://localhost:8000/docs",
    }


@app.get("/styles")
def list_styles(category: Optional[str] = Query(None)):
    styles = get_styles_by_category(category) if category else get_all_styles()
    return {"styles": styles, "total": len(styles), "categories": CATEGORIES}


@app.get("/styles/{style_id}")
def get_style(style_id: str):
    s = get_style_by_id(style_id)
    if not s:
        raise HTTPException(404, f"Style '{style_id}' not found")
    return s


@app.get("/style-thumb/{style_id}")
def style_thumbnail(style_id: str):
    from ml.style_library import get_style_image_path, download_style_image
    style = get_style_by_id(style_id)
    if not style:
        raise HTTPException(404, "Style not found")
    path = get_style_image_path(style_id, STYLE_IMAGES_DIR) or \
           download_style_image(style, STYLE_IMAGES_DIR)
    return FileResponse(str(path), media_type="image/jpeg",
                        headers={"Cache-Control": "public, max-age=86400"})


@app.post("/transfer")
async def transfer_style(
    content: UploadFile = File(...),
    style_id: str       = Query(...),
    alpha: float        = Query(0.8,   ge=0.0, le=1.0),
    sharpen: bool       = Query(True),
    max_size: int       = Query(512,   ge=128,  le=800),
):
    """
    Apply an artistic style to your photo.
    - style_id: get IDs from GET /styles
    - alpha: 0=no effect, 1=full style
    - max_size: smaller = faster on CPU (try 256 for quick preview)
    """
    if content.content_type not in ("image/jpeg","image/png","image/webp","image/jpg"):
        raise HTTPException(400, "Only JPG, PNG, WEBP accepted")
    if not get_style_by_id(style_id):
        raise HTTPException(404, f"Unknown style: {style_id}")

    content_bytes = await content.read()
    if len(content_bytes) > 15 * 1024 * 1024:
        raise HTTPException(413, "Image too large (max 15MB)")

    try:
        output_img, elapsed, method = engine.transfer(
            content_bytes   = content_bytes,
            style_id        = style_id,
            alpha           = alpha,
            max_content_size= max_size,
            sharpen         = sharpen,
        )
    except Exception as e:
        raise HTTPException(500, f"Transfer failed: {e}")

    job_id = str(uuid.uuid4())[:8]
    output_img.save(OUTPUTS_DIR / f"{job_id}.png", "PNG")
    b64 = image_to_base64(output_img, fmt="PNG")
    style_info = get_style_by_id(style_id)

    return JSONResponse({
        "success":           True,
        "job_id":            job_id,
        "style":             style_info["name"],
        "style_id":          style_id,
        "alpha":             alpha,
        "method":            method,
        "inference_seconds": round(elapsed, 2),
        "result_url":        f"/result/{job_id}",
        "result_base64":     f"data:image/png;base64,{b64}",
        "dimensions":        {"width": output_img.width, "height": output_img.height},
    })


@app.post("/transfer/blend")
async def blend_styles(
    content: UploadFile = File(...),
    style_id_a: str     = Query(...),
    style_id_b: str     = Query(...),
    blend: float        = Query(0.5, ge=0.0, le=1.0),
    alpha: float        = Query(0.8, ge=0.0, le=1.0),
):
    content_bytes = await content.read()
    output_img, elapsed, method = engine.transfer_multi_style(
        content_bytes, style_id_a, style_id_b, blend, alpha
    )
    job_id = str(uuid.uuid4())[:8]
    output_img.save(OUTPUTS_DIR / f"{job_id}.png", "PNG")
    b64 = image_to_base64(output_img, fmt="PNG")
    return JSONResponse({
        "success": True, "job_id": job_id,
        "blend": blend, "method": method,
        "inference_seconds": round(elapsed, 2),
        "result_base64": f"data:image/png;base64,{b64}",
    })


@app.get("/result/{job_id}")
def download_result(job_id: str):
    path = OUTPUTS_DIR / f"{job_id}.png"
    if not path.exists():
        raise HTTPException(404, "Result not found or expired")
    return FileResponse(str(path), media_type="image/png",
                        filename=f"styled_{job_id}.png")


@app.get("/health")
def health():
    return {
        "status":       "ok",
        "model_loaded": engine._initialized,
        "neural_mode":  engine._neural_ok,
        "total_styles": len(get_all_styles()),
    }

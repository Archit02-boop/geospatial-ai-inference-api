from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import FileResponse

from app.services.vegetation_analysis import run_vegetation_analysis


app = FastAPI(
    title="Geospatial AI Inference API",
    description="API for Sentinel-2 vegetation condition and potential stress analysis.",
    version="1.0.0",
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_DATA_DIR = PROJECT_ROOT / "data" / "sample_scene"
RESULTS_DIR = PROJECT_ROOT / "results" / "figures"


@app.get("/")
def root():
    return {
        "message": "Geospatial AI Inference API is running.",
        "available_endpoints": [
            "/health",
            "/analyze/sample-vegetation",
        ],
    }


@app.get("/health")
def health_check():
    return {"status": "ok"}
@app.get("/outputs")
def list_outputs():
    """
    List generated output map files.
    """
    if not RESULTS_DIR.exists():
        return {
            "status": "success",
            "message": "No output directory found yet.",
            "files": [],
        }

    files = []

    for file_path in RESULTS_DIR.iterdir():
        if file_path.is_file():
            files.append(
                {
                    "file_name": file_path.name,
                    "path": str(file_path),
                }
            )

    return {
        "status": "success",
        "output_directory": str(RESULTS_DIR),
        "total_files": len(files),
        "files": files,
    }
@app.get("/outputs/{file_name}")
def get_output_file(file_name: str):
    """
    Return a generated output map file.
    """
    file_path = RESULTS_DIR / file_name

    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail=f"Output file not found: {file_name}"
        )

    return FileResponse(
        path=file_path,
        media_type="image/png",
        filename=file_name,
    )
@app.post("/analyze/sample-vegetation")
def analyze_sample_vegetation(
    crop_size: Optional[int] = Query(
        default=1500,
        ge=100,
        le=3000,
        description="Center crop size in pixels.",
    )
):
    """
    Analyze local sample Sentinel-2 bands.

    Expected files in data/sample_scene:
    B02.jp2, B03.jp2, B04.jp2, B08.jp2, B11.jp2
    """
    band_paths = {
        "blue": SAMPLE_DATA_DIR / "B02.jp2",
        "green": SAMPLE_DATA_DIR / "B03.jp2",
        "red": SAMPLE_DATA_DIR / "B04.jp2",
        "nir": SAMPLE_DATA_DIR / "B08.jp2",
        "swir": SAMPLE_DATA_DIR / "B11.jp2",
    }

    missing_files = [
        str(path)
        for path in band_paths.values()
        if not path.exists()
    ]

    if missing_files:
        return {
            "status": "error",
            "message": "Missing required Sentinel-2 band files.",
            "missing_files": missing_files,
            "expected_files": [
                "data/sample_scene/B02.jp2",
                "data/sample_scene/B03.jp2",
                "data/sample_scene/B04.jp2",
                "data/sample_scene/B08.jp2",
                "data/sample_scene/B11.jp2",
            ],
        }

    result = run_vegetation_analysis(
        band_paths=band_paths,
        output_dir=RESULTS_DIR,
        crop_size=crop_size,
    )

    return result
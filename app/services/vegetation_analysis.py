from pathlib import Path
from typing import Dict, Any

import numpy as np
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import rasterio
from rasterio.enums import Resampling


CLASS_NAMES = {
    0: "Very Low / Non-vegetation",
    1: "Potential Stress",
    2: "Moderate Vegetation",
    3: "Healthy Vegetation",
}


def read_band(path: Path) -> np.ndarray:
    with rasterio.open(path) as src:
        band = src.read(1).astype(np.float32)
    return band


def read_and_resample_to_match(source_path: Path, reference_path: Path) -> np.ndarray:
    """
    Resample source band to match the shape of the reference band.

    Used for Sentinel-2 B11 because B11 is 20m while B08 is 10m.
    """
    with rasterio.open(reference_path) as ref:
        ref_shape = ref.shape

    with rasterio.open(source_path) as src:
        resampled = src.read(
            1,
            out_shape=ref_shape,
            resampling=Resampling.bilinear,
        ).astype(np.float32)

    return resampled


def crop_center(array: np.ndarray, crop_size: int = 1500) -> np.ndarray:
    h, w = array.shape

    crop_size = min(crop_size, h, w)

    center_row = h // 2
    center_col = w // 2
    half = crop_size // 2

    row_start = center_row - half
    row_end = row_start + crop_size

    col_start = center_col - half
    col_end = col_start + crop_size

    return array[row_start:row_end, col_start:col_end]


def safe_index(numerator: np.ndarray, denominator: np.ndarray) -> np.ndarray:
    index = numerator / (denominator + 1e-8)
    return np.clip(index, -1, 1)


def compute_indices(
    blue: np.ndarray,
    green: np.ndarray,
    red: np.ndarray,
    nir: np.ndarray,
    swir: np.ndarray,
) -> Dict[str, np.ndarray]:
    ndvi = safe_index(nir - red, nir + red)
    ndwi = safe_index(green - nir, green + nir)
    ndmi = safe_index(nir - swir, nir + swir)

    L = 0.5
    savi = ((nir - red) / (nir + red + L + 1e-8)) * (1 + L)
    savi = np.clip(savi, -1, 1)

    blue_ref = blue / 10000.0
    red_ref = red / 10000.0
    nir_ref = nir / 10000.0

    evi = 2.5 * (
        (nir_ref - red_ref)
        / (nir_ref + 6 * red_ref - 7.5 * blue_ref + 1 + 1e-8)
    )
    evi = np.clip(evi, -1, 1)

    return {
        "ndvi": ndvi,
        "ndwi": ndwi,
        "ndmi": ndmi,
        "savi": savi,
        "evi": evi,
    }


def classify_combined_condition(
    ndvi: np.ndarray,
    ndmi: np.ndarray,
    savi: np.ndarray,
) -> np.ndarray:
    """
    0 = Very Low / Non-vegetation
    1 = Potential Stress
    2 = Moderate Vegetation
    3 = Healthy Vegetation
    """
    condition_map = np.zeros_like(ndvi, dtype=np.uint8)

    moderate_mask = (
        ((ndvi >= 0.3) & (ndvi < 0.6))
        | ((savi >= 0.3) & (savi < 0.6))
    )
    condition_map[moderate_mask] = 2

    stress_mask = (
        (ndvi >= 0.2)
        & (ndvi < 0.4)
        & (ndmi < 0.0)
    )
    condition_map[stress_mask] = 1

    healthy_mask = (ndvi >= 0.5) & (ndmi >= 0.0)
    condition_map[healthy_mask] = 3

    condition_map[ndvi < 0.2] = 0

    return condition_map


def save_map(array: np.ndarray, title: str, path: Path, cmap: str, vmin=None, vmax=None) -> None:
    plt.figure(figsize=(8, 8))
    plt.imshow(array, cmap=cmap, vmin=vmin, vmax=vmax)
    plt.title(title)
    plt.axis("off")
    plt.colorbar()
    plt.savefig(path, dpi=300, bbox_inches="tight")
    plt.close()


def summarize_index(index_array: np.ndarray) -> Dict[str, float]:
    return {
        "min": round(float(index_array.min()), 4),
        "max": round(float(index_array.max()), 4),
        "mean": round(float(index_array.mean()), 4),
    }


def summarize_condition_map(condition_map: np.ndarray) -> Dict[str, Dict[str, Any]]:
    labels, counts = np.unique(condition_map, return_counts=True)
    total_pixels = condition_map.size

    summary = {}

    for label, count in zip(labels, counts):
        label_int = int(label)
        percentage = (int(count) / total_pixels) * 100

        summary[str(label_int)] = {
            "class_name": CLASS_NAMES[label_int],
            "pixel_count": int(count),
            "percentage": round(float(percentage), 2),
        }

    return summary


def run_vegetation_analysis(
    band_paths: Dict[str, Path],
    output_dir: Path,
    crop_size: int = 1500,
) -> Dict[str, Any]:
    """
    Main vegetation analysis pipeline.

    Required band keys:
    blue, green, red, nir, swir
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    blue = read_band(band_paths["blue"])
    green = read_band(band_paths["green"])
    red = read_band(band_paths["red"])
    nir = read_band(band_paths["nir"])

    swir = read_and_resample_to_match(
        source_path=band_paths["swir"],
        reference_path=band_paths["nir"],
    )

    blue_crop = crop_center(blue, crop_size)
    green_crop = crop_center(green, crop_size)
    red_crop = crop_center(red, crop_size)
    nir_crop = crop_center(nir, crop_size)
    swir_crop = crop_center(swir, crop_size)

    indices = compute_indices(
        blue=blue_crop,
        green=green_crop,
        red=red_crop,
        nir=nir_crop,
        swir=swir_crop,
    )

    condition_map = classify_combined_condition(
        ndvi=indices["ndvi"],
        ndmi=indices["ndmi"],
        savi=indices["savi"],
    )

    stress_mask = (condition_map == 1).astype(np.uint8)
    healthy_mask = (condition_map == 3).astype(np.uint8)

    ndvi_path = output_dir / "api_ndvi_map.png"
    ndmi_path = output_dir / "api_ndmi_map.png"
    condition_path = output_dir / "api_condition_map.png"
    stress_path = output_dir / "api_potential_stress_mask.png"
    healthy_path = output_dir / "api_healthy_vegetation_mask.png"

    save_map(indices["ndvi"], "NDVI Map", ndvi_path, "RdYlGn", -1, 1)
    save_map(indices["ndmi"], "NDMI Map", ndmi_path, "BrBG", -1, 1)
    save_map(condition_map, "Combined Vegetation Condition Map", condition_path, "viridis", 0, 3)
    save_map(stress_mask, "Potential Stress Mask", stress_path, "gray", 0, 1)
    save_map(healthy_mask, "Healthy Vegetation Mask", healthy_path, "gray", 0, 1)

    index_summary = {
        name: summarize_index(array)
        for name, array in indices.items()
    }

    condition_summary = summarize_condition_map(condition_map)

    response = {
        "status": "success",
        "crop_size": crop_size,
        "indices": index_summary,
        "condition_distribution": condition_summary,
        "output_files": {
            "ndvi_map": str(ndvi_path),
            "ndmi_map": str(ndmi_path),
            "condition_map": str(condition_path),
            "potential_stress_mask": str(stress_path),
            "healthy_vegetation_mask": str(healthy_path),
        },
        "interpretation_note": (
            "Potential stress indicates low-to-moderate greenness with low moisture signal. "
            "It is not confirmed crop disease and may also represent sparse vegetation, "
            "harvested fields, bare soil, or mixed agricultural/built-up pixels."
        ),
    }

    return response
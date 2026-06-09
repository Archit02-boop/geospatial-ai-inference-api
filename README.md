# Geospatial AI Inference API for Vegetation Stress Analysis

This project implements a FastAPI-based geospatial inference API for Sentinel-2 vegetation condition analysis.

It converts a standalone remote-sensing vegetation stress detection pipeline into a client-friendly backend service. The API loads Sentinel-2 multispectral bands, computes vegetation indices, generates vegetation condition maps, and returns structured JSON outputs along with downloadable map files.

---

## Project Motivation

Remote-sensing analysis is often implemented as local scripts. However, real-world applications usually require deployable services that can be consumed by dashboards, web apps, or client systems.

This project demonstrates how a Sentinel-2 vegetation analysis workflow can be refactored into a reusable API service.

The earlier standalone vegetation project handled the analysis manually through Python scripts. This project converts the same core logic into an API that can be triggered by a client.

---

## Features

* FastAPI backend for geospatial inference
* Sentinel-2 multispectral band processing
* B11 SWIR resampling from 20 m to 10 m
* NDVI, NDWI, NDMI, SAVI, and EVI computation
* Combined vegetation condition classification
* Potential vegetation stress mask generation
* JSON response with index statistics and class distribution
* Endpoint to list generated output maps
* Endpoint to view or download generated map files

---

## Sentinel-2 Bands Used

| Band | Description        | Resolution |
| ---- | ------------------ | ---------: |
| B02  | Blue               |       10 m |
| B03  | Green              |       10 m |
| B04  | Red                |       10 m |
| B08  | Near Infrared      |       10 m |
| B11  | Shortwave Infrared |       20 m |

B11 is resampled to match the 10 m grid of B08 before NDMI computation.

---

## API Endpoints

### Root Endpoint

```text
GET /
```

Returns basic information about the API and available endpoints.

---

### Health Check

```text
GET /health
```

Example response:

```json
{
  "status": "ok"
}
```

---

### Run Vegetation Analysis

```text
POST /analyze/sample-vegetation?crop_size=1500
```

This endpoint analyzes the local Sentinel-2 sample scene placed inside:

```text
data/sample_scene/
```

Expected files:

```text
B02.jp2
B03.jp2
B04.jp2
B08.jp2
B11.jp2
```

The endpoint returns:

* NDVI, NDWI, NDMI, SAVI, and EVI statistics
* vegetation condition distribution
* generated output file paths
* interpretation note

---

### List Generated Outputs

```text
GET /outputs
```

This endpoint returns the list of generated output map files.

Example output files:

```text
api_ndvi_map.png
api_ndmi_map.png
api_condition_map.png
api_potential_stress_mask.png
api_healthy_vegetation_mask.png
```

---

### View or Download Output Map

```text
GET /outputs/{file_name}
```

Example:

```text
GET /outputs/api_condition_map.png
```

This returns the generated condition map image.

---

## Vegetation Indices

| Index | Formula                                          | Purpose                    |
| ----- | ------------------------------------------------ | -------------------------- |
| NDVI  | `(NIR - Red) / (NIR + Red)`                      | Vegetation greenness       |
| NDWI  | `(Green - NIR) / (Green + NIR)`                  | Water indication           |
| NDMI  | `(NIR - SWIR) / (NIR + SWIR)`                    | Vegetation/canopy moisture |
| SAVI  | `((NIR - Red) / (NIR + Red + L)) x (1 + L)`      | Soil-adjusted vegetation   |
| EVI   | `2.5 x (NIR - Red) / (NIR + 6Red - 7.5Blue + 1)` | Enhanced vegetation signal |

---

## Vegetation Condition Classes

The API uses NDVI, NDMI, and SAVI to generate the final vegetation condition map.

| Class | Meaning                   | Rule                                       |
| ----: | ------------------------- | ------------------------------------------ |
|     0 | Very Low / Non-vegetation | `NDVI < 0.2`                               |
|     1 | Potential Stress          | `0.2 <= NDVI < 0.4` and `NDMI < 0`         |
|     2 | Moderate Vegetation       | `0.3 <= NDVI < 0.6` or `0.3 <= SAVI < 0.6` |
|     3 | Healthy Vegetation        | `NDVI >= 0.5` and `NDMI >= 0`              |

The stress class represents potential vegetation stress, not confirmed crop disease.

---

## Example API Response

The API returns a structured JSON response like this:

```json
{
  "status": "success",
  "crop_size": 1500,
  "indices": {
    "ndvi": {
      "min": -0.1117,
      "max": 0.632,
      "mean": 0.1695
    },
    "ndwi": {
      "min": -0.6052,
      "max": 0.1121,
      "mean": -0.2128
    },
    "ndmi": {
      "min": -0.3101,
      "max": 0.3151,
      "mean": -0.0524
    },
    "savi": {
      "min": -0.1676,
      "max": 0.948,
      "mean": 0.2543
    },
    "evi": {
      "min": -1.0,
      "max": 1.0,
      "mean": 0.1677
    }
  },
  "condition_distribution": {
    "0": {
      "class_name": "Very Low / Non-vegetation",
      "pixel_count": 1574279,
      "percentage": 69.97
    },
    "1": {
      "class_name": "Potential Stress",
      "pixel_count": 98695,
      "percentage": 4.39
    },
    "2": {
      "class_name": "Moderate Vegetation",
      "pixel_count": 475129,
      "percentage": 21.12
    },
    "3": {
      "class_name": "Healthy Vegetation",
      "pixel_count": 101897,
      "percentage": 4.53
    }
  },
  "output_files": {
    "ndvi_map": "results/figures/api_ndvi_map.png",
    "ndmi_map": "results/figures/api_ndmi_map.png",
    "condition_map": "results/figures/api_condition_map.png",
    "potential_stress_mask": "results/figures/api_potential_stress_mask.png",
    "healthy_vegetation_mask": "results/figures/api_healthy_vegetation_mask.png"
  }
}
```

---

## Output Maps

The API generates the following output maps:

| Output File                       | Description                             |
| --------------------------------- | --------------------------------------- |
| `api_ndvi_map.png`                | NDVI greenness map                      |
| `api_ndmi_map.png`                | NDMI moisture map                       |
| `api_condition_map.png`           | Final combined vegetation condition map |
| `api_potential_stress_mask.png`   | Binary potential stress mask            |
| `api_healthy_vegetation_mask.png` | Binary healthy vegetation mask          |

The `api_condition_map.png` file is the main visual summary of the analysis. It combines greenness, moisture, and soil-adjusted vegetation signals into one final vegetation condition map.
- Saves numerical analysis summary as `results/metrics/api_analysis_summary.json`
---

## Project Structure

```text
geospatial-ai-inference-api/
|
|-- app/
|   |-- __init__.py
|   |-- main.py
|   |
|   |-- services/
|   |   |-- __init__.py
|   |   |-- vegetation_analysis.py
|   |
|   |-- utils/
|       |-- __init__.py
|
|-- data/
|   |-- sample_scene/
|
|-- results/
|   |-- figures/
|   |-- metrics/
|
|-- requirements.txt
|-- README.md
|-- .gitignore
```

---

## How to Run

### 1. Create Virtual Environment

```powershell
python -m venv venv
.\venv\Scripts\activate
```

---

### 2. Install Dependencies

```powershell
pip install -r requirements.txt
```

---

### 3. Add Sentinel-2 Bands

Place the following Sentinel-2 `.jp2` files inside:

```text
data/sample_scene/
```

Required files:

```text
B02.jp2
B03.jp2
B04.jp2
B08.jp2
B11.jp2
```

---

### 4. Start the API

```powershell
uvicorn app.main:app --reload
```

Open Swagger UI:

```text
http://127.0.0.1:8000/docs
```

---

## Example API Flow

### Step 1: Check API health

```text
GET /health
```

Expected response:

```json
{
  "status": "ok"
}
```

---

### Step 2: Run vegetation analysis

```text
POST /analyze/sample-vegetation?crop_size=1500
```

This computes vegetation indices, creates condition maps, and returns JSON statistics.

---

### Step 3: List generated outputs

```text
GET /outputs
```

This lists the generated map files.

---

### Step 4: View final condition map

```text
GET /outputs/api_condition_map.png
```

This returns the final combined vegetation condition map.

---

## Client-Friendly Design

This API provides two types of outputs:

1. Machine-readable output

   * JSON statistics
   * index summaries
   * class-wise condition distribution
   * generated file paths

2. Human-readable output

   * downloadable vegetation maps
   * condition map
   * stress mask
   * healthy vegetation mask

This makes the backend suitable for integration with dashboards, web applications, or decision-support systems.

---

## Important Interpretation Note

The potential stress class does not confirm crop disease.

Low vegetation index values may correspond to:

* sparse vegetation
* weak crop growth
* water-stressed vegetation
* harvested fields
* bare soil
* built-up or road pixels
* mixed vegetation-soil pixels

Therefore, the API identifies potential stress zones using spectral-index rules. Confirmed crop disease detection would require additional evidence such as ground-truth labels, crop-type information, field observations, multi-date imagery, or disease-specific spectral signatures.

---

## Technical Note

This API is built from the logic of a standalone Sentinel-2 vegetation stress detection pipeline.

The original workflow was script-based and manually executed. This project refactors the core remote-sensing logic into reusable Python service functions and exposes it through FastAPI endpoints.

The API provides both structured JSON outputs and downloadable map outputs.

---

## Tech Stack

* Python
* FastAPI
* Uvicorn
* Rasterio
* NumPy
* Matplotlib
* Pydantic
* Sentinel-2 L2A imagery

---

## Resume Summary

Built a FastAPI-based geospatial inference API for Sentinel-2 vegetation condition analysis. Refactored a remote-sensing spectral-index pipeline into reusable backend services that compute NDVI, NDWI, NDMI, SAVI, and EVI, classify vegetation condition, and return JSON statistics with downloadable map outputs.

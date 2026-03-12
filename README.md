# Data Engineering & Fullstack Assignment Solution

This repository contains the complete end-to-end solution for the data pipeline and fullstack dashboard assignment.

## Directory Structure
- `clean_data.py`: Part 1 script to sanitize and transform raw CSVs.
- `analyze.py`: Part 2 script to merge datasets and compute business metrics.
- `generate_data.py`: A script I wrote to simulate the raw data dynamically using `pandas` and `faker` (since none was provided).
- `data/raw/`: Generated uncleaned datasets.
- `data/processed/`: Resulting datasets ready for API serving.
- `backend/`: FastAPI application containing `main.py` and `Dockerfile`.
- `frontend/`: Vanilla HTML/JS frontend using `Chart.js` for dynamic visualizations.
- `tests/`: `pytest` scripts for data cleaning functions.
- `docker-compose.yml`: Container orchestration to run the backend and mount data files easily.

## Pre-requisites
- Python 3.9+ installed
- Node.js (Optional, just for quick static server like Live Server)
- Docker & Docker Compose (If running via containers)
- Required python packages: `pip install pandas numpy fastapi uvicorn pydantic faker pytest requests chart.js` (or via `requirements.txt`)

## How to Run the Solution

### 1. Data Pipeline
First, create your virtual environment and install the root dependencies, then run the pipeline scripts.
```bash
# 1. Generate the initial random data
python generate_data.py

# 2. Run Data Cleaning (Part 1)
python clean_data.py

# 3. Run Data Merging and Analysis (Part 2)
python analyze.py
```

### 2. Backend Server (Part 3)
You can run the backend server in two ways:

**Option A: Locally via Uvicorn**
```bash
cd backend
pip install -r requirements.txt
python main.py
```
This will start the FastAPI server at `http://localhost:8000`.

**Option B: Via Docker (Bonus)**
From the root directory (where `docker-compose.yml` is located):
```bash
docker-compose up --build
```
This will containerize the backend and bind-mount `./data/processed` into the container, exposing the same `http://localhost:8000`.

### 3. Frontend Dashboard (Part 3)
The frontend is a lightweight Single Page Application (SPA). To view it:
Simply open `frontend/index.html` in any modern web browser or use a quick static server:
```bash
cd frontend
python -m http.server 3000
```
Then navigate to `http://localhost:3000`.

### 4. Running Unit Tests (Bonus)
The project includes pytest unit tests for the complex cleaning and deduplication logic.
```bash
python -m pytest tests/
```

## Features Implemented
- **Full Data Cleaning:** Handled missing rows, regex and format standardizations, missing median insertions, dropping unrecoverables.
- **Robust Joining:** Accurate table merges and aggregation logic in Pandas.
- **FastAPI Backend:** Fully featured API with `CORSMiddleware` and `HTTPException` error captures and Health checks.
- **Interactive UI:** Line charts, Doughnut charts, KPIs using `Chart.js`. Responsive grid implemented using `Tailwind CSS`.
- **Bonus:** User table Search box.
- **Bonus:** Date-range chart filtering.
- **Bonus:** Backend Dockerization.
- **Bonus:** High code coverage pytest assertions.

## Assumptions Made
1. Missing emails shouldn't drop the row; it only flags `is_valid_email = False`.
2. Standardized region `Unknown` implies a valid region category for KPI aggregations.
3. Churn is defined by `90 days` relative to the **global maximum date across the entire dataset orders**, rather than relative to today's clock, making the analysis timeframe-agnostic and robust to legacy snapshots.
4. Total spend is computed purely on `completed` orders.

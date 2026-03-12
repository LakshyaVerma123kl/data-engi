from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
from pathlib import Path

app = FastAPI(title="Data Dashboard API")

# Setup CORS for the frontend to access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"

def load_csv_data(filename):
    filepath = DATA_DIR / filename
    try:
        df = pd.read_csv(filepath)
        # Convert NaN to None for JSON serialization
        df = df.where(pd.notnull(df), None)
        return df.to_dict(orient="records")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Data file '{filename}' not found.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/api/revenue")
def get_revenue():
    """Returns monthly revenue data."""
    return load_csv_data("monthly_revenue.csv")

@app.get("/api/top-customers")
def get_top_customers():
    """Returns the top 10 customers list."""
    # Already limited to 10 in analyze.py, but enforce it here as well just in case
    data = load_csv_data("top_customers.csv")
    return data[:10]

@app.get("/api/categories")
def get_categories():
    """Returns category performance data."""
    return load_csv_data("category_performance.csv")

@app.get("/api/regions")
def get_regions():
    """Returns regional analysis data."""
    return load_csv_data("regional_analysis.csv")

# Ensure this script can be run directly using uvicorn
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

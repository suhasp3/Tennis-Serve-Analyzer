import os
import uuid
import shutil
from pathlib import Path
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json

# Import the tennis analysis engine
from tennis_analyzer import TennisServeAnalyzer, ServeComparator

app = FastAPI(title="Tennis Serve Analyzer API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create uploads directory
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# Initialize analyzer and comparator
analyzer = TennisServeAnalyzer()
comparator = ServeComparator()

# Pydantic models
class AnalysisResult(BaseModel):
    analysis_id: str
    metrics: Dict[str, Any]
    comparison: Dict[str, Any]
    recommendations: List[str]
    timestamps: Dict[str, float]

class ServeMetrics(BaseModel):
    knee_angles: List[float]
    elbow_angles: List[float]
    hip_shoulder_sep: List[float]
    timestamps: List[float]
    key_events: Dict[str, float]

@app.get("/api/")
async def root():
    return {"message": "Tennis Serve Analyzer API is running!"}

@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "service": "tennis-serve-analyzer"}

@app.post("/api/analyze-serve", response_model=AnalysisResult)
async def analyze_serve(file: UploadFile = File(...)):
    """Analyze uploaded tennis serve video and compare with professional baseline"""
    
    if not file.filename.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
        raise HTTPException(status_code=400, detail="Invalid file format. Please upload a video file.")
    
    # Generate unique analysis ID
    analysis_id = str(uuid.uuid4())
    
    # Save uploaded file
    file_path = UPLOAD_DIR / f"{analysis_id}_{file.filename}"
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Analyze the serve
        user_metrics = analyzer.analyze_video(str(file_path))
        
        # Load Djokovic baseline (from existing analysis)
        djokovic_baseline = analyzer.load_djokovic_baseline()
        
        # Compare with professional serve
        comparison_results = comparator.compare_serves(user_metrics, djokovic_baseline)
        
        # Generate recommendations
        recommendations = comparator.generate_recommendations(comparison_results)
        
        # Prepare response
        result = AnalysisResult(
            analysis_id=analysis_id,
            metrics=user_metrics,
            comparison=comparison_results,
            recommendations=recommendations,
            timestamps=user_metrics.get('key_events', {})
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")
    
    finally:
        # Clean up uploaded file
        if file_path.exists():
            file_path.unlink()

@app.get("/api/djokovic-baseline")
async def get_djokovic_baseline():
    """Get Djokovic's serve baseline metrics for reference"""
    try:
        baseline = analyzer.load_djokovic_baseline()
        return {"baseline": baseline}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load baseline: {str(e)}")

@app.post("/api/compare-multiple")
async def compare_multiple_serves(analysis_ids: List[str]):
    """Compare multiple serve analyses for consistency tracking"""
    # This will be implemented for tracking improvement over time
    return {"message": "Multiple serve comparison - coming soon!"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
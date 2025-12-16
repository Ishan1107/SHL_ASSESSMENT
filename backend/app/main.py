"""
FastAPI Main Application

SHL Assessment Recommendation System API
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.routes import health, recommend

# Load environment variables
load_dotenv()

# Create FastAPI app
app = FastAPI(
    title="SHL Assessment Recommender",
    description="AI-powered recommendation engine for SHL assessments based on job descriptions",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, tags=["Health"])
app.include_router(recommend.router, tags=["Recommendations"])


@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": "SHL Assessment Recommender API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "recommend": "/recommend"
        }
    }

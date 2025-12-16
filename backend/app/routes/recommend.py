"""
Recommendation Endpoint
"""
from fastapi import APIRouter, HTTPException

from app.models.schemas import RecommendRequest, RecommendResponse, AssessmentRecommendation
from app.services.recommender import RecommendationService

router = APIRouter()

# Initialize recommendation service
recommendation_service = None


def get_recommendation_service():
    """Get or initialize the recommendation service"""
    global recommendation_service
    if recommendation_service is None:
        recommendation_service = RecommendationService()
    return recommendation_service


@router.post("/recommend", response_model=RecommendResponse)
async def get_recommendations(request: RecommendRequest):
    """
    Get assessment recommendations based on a job description or query.
    
    Args:
        request: RecommendRequest containing the query
        
    Returns:
        RecommendResponse: List of 1-10 recommended assessments
    """
    try:
        service = get_recommendation_service()
        recommendations = service.get_recommendations(request.query)
        
        if not recommendations:
            raise HTTPException(
                status_code=404,
                detail="No matching assessments found for the given query"
            )
        
        return RecommendResponse(recommended_assessments=recommendations)
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating recommendations: {str(e)}"
        )

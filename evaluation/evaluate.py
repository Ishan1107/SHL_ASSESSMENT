"""
Evaluation Script for SHL Assessment Recommender

Calculates Recall@10 against the labeled training data.
"""
import pandas as pd
import requests
import json
from typing import List, Set
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

API_URL = "http://localhost:8000/recommend"


def load_training_data(filepath: str = "../Gen_AI Dataset.xlsx") -> pd.DataFrame:
    """Load the labeled training data"""
    # Try multiple paths
    paths_to_try = [
        filepath,
        "Gen_AI Dataset.xlsx",
        "../Gen_AI Dataset.xlsx",
        os.path.join(os.path.dirname(__file__), "..", "Gen_AI Dataset.xlsx"),
        os.path.join(os.path.dirname(__file__), "..", "..", "Gen_AI Dataset.xlsx")
    ]
    
    for path in paths_to_try:
        if os.path.exists(path):
            return pd.read_excel(path)
    
    raise FileNotFoundError(f"Could not find training data. Tried: {paths_to_try}")


def get_recommendations(query: str, k: int = 10) -> List[str]:
    """
    Get recommendations from the API.
    
    Args:
        query: Job description or query text
        k: Number of recommendations to get
        
    Returns:
        List of recommended assessment URLs
    """
    try:
        response = requests.post(
            API_URL,
            json={"query": query},
            timeout=30
        )
        response.raise_for_status()
        data = response.json()
        
        # Extract URLs from recommendations
        urls = [r["url"] for r in data.get("recommended_assessments", [])]
        return urls[:k]
    
    except Exception as e:
        print(f"Error getting recommendations: {e}")
        return []


def normalize_url(url: str) -> str:
    """Normalize URL for comparison"""
    url = url.lower().strip()
    # Remove trailing slashes
    url = url.rstrip('/')
    # Handle different URL formats
    url = url.replace('/solutions/products/', '/products/')
    return url


def calculate_recall_at_k(predicted: List[str], actual: Set[str], k: int = 10) -> float:
    """
    Calculate Recall@K for a single query.
    
    Recall@K = (Number of relevant items in top K) / (Total relevant items)
    
    Args:
        predicted: List of predicted URLs (ordered)
        actual: Set of ground truth URLs
        k: K value for recall
        
    Returns:
        Recall@K score between 0 and 1
    """
    if not actual:
        return 0.0
    
    # Normalize URLs for comparison
    predicted_normalized = {normalize_url(url) for url in predicted[:k]}
    actual_normalized = {normalize_url(url) for url in actual}
    
    # Count matches
    matches = len(predicted_normalized & actual_normalized)
    
    return matches / len(actual_normalized)


def evaluate_system(df: pd.DataFrame) -> dict:
    """
    Evaluate the recommendation system on all queries.
    
    Args:
        df: DataFrame with Query and Assessment_url columns
        
    Returns:
        Dictionary with evaluation metrics
    """
    # Group by query to get all relevant URLs for each query
    query_groups = df.groupby('Query')['Assessment_url'].apply(set).to_dict()
    
    print(f"\nEvaluating on {len(query_groups)} unique queries...")
    print("=" * 60)
    
    recall_scores = []
    results = []
    
    for i, (query, actual_urls) in enumerate(query_groups.items(), 1):
        print(f"\nQuery {i}/{len(query_groups)}:")
        print(f"  Text: {query[:80]}...")
        
        # Get predictions
        predicted_urls = get_recommendations(query, k=10)
        
        # Calculate recall
        recall = calculate_recall_at_k(predicted_urls, actual_urls, k=10)
        recall_scores.append(recall)
        
        print(f"  Relevant items: {len(actual_urls)}")
        print(f"  Predictions: {len(predicted_urls)}")
        print(f"  Recall@10: {recall:.3f}")
        
        results.append({
            "query": query[:100] + "...",
            "actual_count": len(actual_urls),
            "predicted_count": len(predicted_urls),
            "recall_at_10": recall
        })
    
    # Calculate mean recall
    mean_recall = sum(recall_scores) / len(recall_scores) if recall_scores else 0
    
    print("\n" + "=" * 60)
    print(f"MEAN RECALL@10: {mean_recall:.4f}")
    print("=" * 60)
    
    return {
        "mean_recall_at_10": mean_recall,
        "num_queries": len(query_groups),
        "individual_scores": recall_scores,
        "results": results
    }


def generate_test_predictions(test_queries: List[str], output_file: str = "predictions.csv"):
    """
    Generate predictions for test queries and save to CSV.
    
    Args:
        test_queries: List of test query strings
        output_file: Output CSV file path
    """
    print(f"\nGenerating predictions for {len(test_queries)} test queries...")
    
    rows = []
    for query in test_queries:
        print(f"\nProcessing: {query[:60]}...")
        predictions = get_recommendations(query, k=10)
        
        for url in predictions:
            rows.append({
                "Query": query,
                "Assessment_url": url
            })
    
    # Create DataFrame and save
    df = pd.DataFrame(rows)
    df.to_csv(output_file, index=False)
    print(f"\nPredictions saved to {output_file}")
    print(f"Total rows: {len(rows)}")


def main():
    """Main evaluation script"""
    print("SHL Assessment Recommender - Evaluation Script")
    print("=" * 60)
    
    # Check if API is running
    try:
        response = requests.get("http://localhost:8000/health")
        if response.status_code != 200:
            print("Error: API is not healthy")
            return
    except requests.ConnectionError:
        print("Error: Cannot connect to API. Make sure the server is running.")
        print("Run: uvicorn app.main:app --reload")
        return
    
    # Load training data
    try:
        df = load_training_data()
        print(f"Loaded {len(df)} labeled examples")
    except FileNotFoundError as e:
        print(f"Error: {e}")
        return
    
    # Run evaluation
    results = evaluate_system(df)
    
    # Save results
    with open("evaluation_results.json", 'w') as f:
        json.dump(results, f, indent=2)
    print("\nResults saved to evaluation_results.json")


if __name__ == "__main__":
    main()

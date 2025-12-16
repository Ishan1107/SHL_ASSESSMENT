"""
Script to initialize the vector database with scraped assessments.

Run this after scraping to populate the database.
"""
import json
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.vector_db import get_vector_db


def load_assessments(filepath: str = "data/assessments.json"):
    """Load assessments from JSON file"""
    if not os.path.exists(filepath):
        print(f"Error: {filepath} not found. Run the scraper first.")
        return []
    
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def init_database():
    """Initialize the vector database with assessments"""
    print("Loading assessments...")
    assessments = load_assessments()
    
    if not assessments:
        print("No assessments to load.")
        return
    
    print(f"Found {len(assessments)} assessments")
    
    # Initialize vector DB
    print("Initializing vector database...")
    vector_db = get_vector_db()
    
    # Check if already populated
    existing_count = vector_db.get_count()
    if existing_count > 0:
        print(f"Database already has {existing_count} assessments.")
        response = input("Do you want to clear and reload? (y/n): ")
        if response.lower() == 'y':
            print("Clearing database...")
            vector_db.clear()
        else:
            print("Keeping existing data.")
            return
    
    # Add assessments
    print("Adding assessments to vector database...")
    print("This may take a few minutes for embedding generation...")
    
    count = vector_db.add_assessments(assessments)
    print(f"Successfully added {count} assessments to the database")
    print(f"Total assessments in database: {vector_db.get_count()}")


if __name__ == "__main__":
    init_database()

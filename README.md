# SHL Assessment Recommendation System

AI-powered recommendation engine for SHL assessments based on job descriptions.

## Quick Start

### 1. Install Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 2. Set Up Environment
```bash
cp .env.example .env
# Edit .env and add your GROQ_API_KEY
```

### 3. Run the Scraper
```bash
python scraper/shl_scraper.py
```

### 4. Initialize Vector Database
```bash
python scripts/init_db.py
```

### 5. Start the API Server
```bash
uvicorn app.main:app --reload
```

### 6. Open Frontend
Open `frontend/index.html` in your browser.

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/recommend` | POST | Get assessment recommendations |

### Example Request
```bash
curl -X POST http://localhost:8000/recommend \
  -H "Content-Type: application/json" \
  -d '{"query": "Java developer with collaboration skills"}'
```

## Evaluation
```bash
cd evaluation
python evaluate.py
```

## Tech Stack
- **Backend**: FastAPI, ChromaDB, Groq LLM
- **Frontend**: Vanilla HTML/CSS/JS
- **Embeddings**: Sentence Transformers

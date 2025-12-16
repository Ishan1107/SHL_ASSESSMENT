"""
Recommendation Service using Groq LLM

Combines vector search with LLM-based reranking for better recommendations.
"""
import os
from typing import List, Dict, Any, Optional
from groq import Groq

from app.services.vector_db import get_vector_db
from app.models.schemas import AssessmentRecommendation


class RecommendationService:
    """
    RAG-based recommendation service for SHL assessments.
    
    Pipeline:
    1. Query → Vector Search (retrieve candidates)
    2. LLM Reranking (optional, for better relevance)
    3. Balance results across test types
    """
    
    def __init__(self):
        """Initialize the recommendation service"""
        self.vector_db = get_vector_db()
        
        # Initialize Groq client
        api_key = os.getenv("GROQ_API_KEY")
        self.groq_client = Groq(api_key=api_key) if api_key else None
        
        # Model to use for reranking
        self.model = "llama-3.1-8b-instant"
    
    def get_recommendations(
        self, 
        query: str, 
        max_results: int = 10,
        use_llm_rerank: bool = True
    ) -> List[AssessmentRecommendation]:
        """
        Get assessment recommendations for a query.
        
        Args:
            query: Job description or natural language query
            max_results: Maximum number of results to return (1-10)
            use_llm_rerank: Whether to use LLM for reranking
            
        Returns:
            List of AssessmentRecommendation objects
        """
        # Step 1: Vector search to get candidates
        candidates = self.vector_db.search(query, n_results=20)
        
        if not candidates:
            return []
        
        # Step 2: LLM reranking (if available and enabled)
        if use_llm_rerank and self.groq_client:
            candidates = self._llm_rerank(query, candidates, max_results)
        else:
            candidates = candidates[:max_results]
        
        # Step 3: Balance results across test types
        balanced = self._balance_test_types(candidates, query)
        
        # Convert to response format
        recommendations = []
        for c in balanced[:max_results]:
            rec = AssessmentRecommendation(
                name=c.get("name", ""),
                url=c.get("url", ""),
                type=c.get("test_type", []),
                duration=c.get("duration"),
                description=c.get("description", "")[:200],
                remote_testing=c.get("remote_testing", False),
                adaptive_testing=c.get("adaptive_testing", False)
            )
            recommendations.append(rec)
        
        return recommendations
    
    def _llm_rerank(
        self, 
        query: str, 
        candidates: List[Dict], 
        top_k: int
    ) -> List[Dict]:
        """
        Use Groq LLM to rerank candidates based on relevance.
        
        Args:
            query: Original query
            candidates: List of candidate assessments
            top_k: Number of top results to return
            
        Returns:
            Reranked list of candidates
        """
        try:
            # Prepare candidate list for prompt
            candidate_text = "\n".join([
                f"{i+1}. {c['name']} (Types: {c.get('test_type', [])}, Duration: {c.get('duration', 'N/A')})"
                for i, c in enumerate(candidates[:15])  # Limit to avoid token limits
            ])
            
            prompt = f"""You are an expert HR assessment consultant. Given a job requirement query and a list of potential assessments, rank the TOP {top_k} most relevant assessments.

JOB REQUIREMENT:
{query}

AVAILABLE ASSESSMENTS:
{candidate_text}

Instructions:
1. Consider both technical skills AND soft skills mentioned in the query
2. Balance assessments across different types (Knowledge/Skills, Personality, Ability)
3. Consider duration constraints if mentioned in the query

Return ONLY the numbers of the top {top_k} assessments in order of relevance, one per line.
Example format:
1
5
3
..."""

            response = self.groq_client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=100
            )
            
            # Parse response to get indices
            result_text = response.choices[0].message.content
            indices = []
            for line in result_text.strip().split('\n'):
                try:
                    idx = int(line.strip().split('.')[0]) - 1
                    if 0 <= idx < len(candidates):
                        indices.append(idx)
                except (ValueError, IndexError):
                    continue
            
            # Reorder candidates
            if indices:
                reranked = [candidates[i] for i in indices if i < len(candidates)]
                # Add remaining candidates not in reranked list
                for c in candidates:
                    if c not in reranked and len(reranked) < top_k:
                        reranked.append(c)
                return reranked[:top_k]
        
        except Exception as e:
            print(f"LLM reranking failed: {e}")
        
        return candidates[:top_k]
    
    def _balance_test_types(
        self, 
        candidates: List[Dict], 
        query: str
    ) -> List[Dict]:
        """
        Balance results across different test types.
        
        If query mentions both technical and behavioral requirements,
        ensure results include both K (Knowledge) and P (Personality) types.
        
        Args:
            candidates: List of candidate assessments
            query: Original query
            
        Returns:
            Balanced list of candidates
        """
        query_lower = query.lower()
        
        # Check if query mentions both technical and soft skills
        technical_keywords = ['java', 'python', 'sql', 'programming', 'technical', 'coding', 
                            'developer', 'engineer', 'analyst', 'data']
        soft_keywords = ['collaborate', 'communication', 'team', 'leadership', 'personality',
                        'behavior', 'interpersonal', 'management', 'cultural']
        
        has_technical = any(kw in query_lower for kw in technical_keywords)
        has_soft = any(kw in query_lower for kw in soft_keywords)
        
        # If query is multi-domain, try to balance
        if has_technical and has_soft:
            technical_results = []
            soft_results = []
            other_results = []
            
            for c in candidates:
                types = c.get('test_type', [])
                if 'K' in types or 'A' in types:
                    technical_results.append(c)
                elif 'P' in types or 'B' in types:
                    soft_results.append(c)
                else:
                    other_results.append(c)
            
            # Interleave results
            balanced = []
            tech_idx, soft_idx, other_idx = 0, 0, 0
            
            while len(balanced) < len(candidates):
                if tech_idx < len(technical_results):
                    balanced.append(technical_results[tech_idx])
                    tech_idx += 1
                if soft_idx < len(soft_results) and len(balanced) < len(candidates):
                    balanced.append(soft_results[soft_idx])
                    soft_idx += 1
                if other_idx < len(other_results) and len(balanced) < len(candidates):
                    balanced.append(other_results[other_idx])
                    other_idx += 1
                
                # Safety check to prevent infinite loop
                if tech_idx >= len(technical_results) and soft_idx >= len(soft_results) and other_idx >= len(other_results):
                    break
            
            return balanced
        
        return candidates
    
    def analyze_query(self, query: str) -> Dict[str, Any]:
        """
        Analyze the query to understand requirements.
        
        Args:
            query: Input query
            
        Returns:
            Dictionary with query analysis
        """
        query_lower = query.lower()
        
        analysis = {
            "has_technical_requirements": False,
            "has_soft_skill_requirements": False,
            "duration_constraint": None,
            "job_level": None
        }
        
        # Check for technical requirements
        if any(kw in query_lower for kw in ['java', 'python', 'sql', 'coding', 'technical', 'programming']):
            analysis["has_technical_requirements"] = True
        
        # Check for soft skill requirements
        if any(kw in query_lower for kw in ['collaborate', 'team', 'communication', 'leadership']):
            analysis["has_soft_skill_requirements"] = True
        
        # Check for duration
        import re
        duration_match = re.search(r'(\d+)\s*(minutes?|mins?|hours?|hrs?)', query_lower)
        if duration_match:
            analysis["duration_constraint"] = duration_match.group(0)
        
        # Check for job level
        if 'entry' in query_lower or 'junior' in query_lower or 'graduate' in query_lower:
            analysis["job_level"] = "Entry Level"
        elif 'senior' in query_lower or 'experienced' in query_lower:
            analysis["job_level"] = "Senior"
        elif 'mid' in query_lower:
            analysis["job_level"] = "Mid Level"
        
        return analysis

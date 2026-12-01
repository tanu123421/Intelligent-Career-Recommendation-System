"""
Recommendation Algorithms Package.
Exposes the core deterministic weighted recommendation engine and secondary ML similarity benchmark.
"""

from backend.app.recommendation.engine import CareerRecommendationEngine
from backend.app.recommendation.similarity import TFIDFSimilarityEngine

__all__ = ["CareerRecommendationEngine", "TFIDFSimilarityEngine"]

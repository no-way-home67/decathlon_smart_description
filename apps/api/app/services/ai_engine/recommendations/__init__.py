"""Recommendation engine (deterministic ranking, optional LLM wording)."""
from .engine import recommend_products
from .metrics import ndcg_at_k, precision_at_k

__all__ = ["recommend_products", "precision_at_k", "ndcg_at_k"]

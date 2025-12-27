"""
Shared singleton instances for heavy resources.
This module ensures TextAnalyzer and VectorSessionManager are only instantiated ONCE
across the entire application, avoiding repeated model loading.
"""

import logging

logger = logging.getLogger(__name__)

# Lazy-loaded singletons
_text_analyzer = None
_vector_manager = None


def get_text_analyzer():
    """Get the singleton TextAnalyzer instance (lazy initialization)."""
    global _text_analyzer
    if _text_analyzer is None:
        from tools.text_analyzer import TextAnalyzer
        logger.info("Initializing shared TextAnalyzer (singleton)...")
        _text_analyzer = TextAnalyzer()
    return _text_analyzer


def get_vector_manager():
    """Get the singleton VectorSessionManager instance (lazy initialization)."""
    global _vector_manager
    if _vector_manager is None:
        from memory.vector_store import VectorSessionManager
        logger.info("Initializing shared VectorSessionManager (singleton)...")
        _vector_manager = VectorSessionManager()
    return _vector_manager

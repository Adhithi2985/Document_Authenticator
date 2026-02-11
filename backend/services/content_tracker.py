"""
Content Tracker Service
Tracks document uniqueness and detects duplicates to ensure different outputs for different documents.
"""
import hashlib
import json
from datetime import datetime
from typing import Dict, Optional

# In-memory storage for this session (could be moved to database later)
_document_cache = {}

def calculate_content_hash(extracted_data: Dict) -> str:
    """
    Calculate a unique hash based on extracted document content.
    """
    # Create a stable string representation of the extracted data
    content_str = json.dumps(extracted_data, sort_keys=True)
    return hashlib.sha256(content_str.encode()).hexdigest()[:16]

def check_document_uniqueness(extracted_data: Dict) -> Dict:
    """
    Check if this document content has been seen before.
    Returns uniqueness information.
    """
    content_hash = calculate_content_hash(extracted_data)
    
    if content_hash in _document_cache:
        # Document seen before
        previous = _document_cache[content_hash]
        return {
            "is_unique": False,
            "hash": content_hash,
            "first_seen": previous["timestamp"],
            "occurrence_count": previous["count"] + 1,
            "warning": f"[WARN] DUPLICATE: This exact document was uploaded {previous['count']} time(s) before"
        }
    else:
        # New unique document
        _document_cache[content_hash] = {
            "timestamp": datetime.now().isoformat(),
            "count": 1,
            "data": extracted_data
        }
        return {
            "is_unique": True,
            "hash": content_hash,
            "first_seen": datetime.now().isoformat(),
            "occurrence_count": 1,
            "warning": None
        }

def get_session_stats() -> Dict:
    """
    Get statistics about documents processed in this session.
    """
    return {
        "total_unique_documents": len(_document_cache),
        "total_uploads": sum(doc["count"] for doc in _document_cache.values())
    }

def clear_cache():
    """
    Clear the document cache (useful for testing).
    """
    global _document_cache
    _document_cache = {}

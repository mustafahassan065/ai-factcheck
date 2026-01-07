import time
from typing import Any, Optional
import hashlib

class SimpleCache:
    """Simple cache to avoid duplicate API calls - ADDS performance"""
    
    def __init__(self, ttl_seconds: int = 3600):
        self.cache = {}
        self.ttl = ttl_seconds
    
    def get_key(self, text: str) -> str:
        """Create cache key from text"""
        return hashlib.md5(text.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        """Get cached item if exists and not expired"""
        if key in self.cache:
            item, timestamp = self.cache[key]
            if time.time() - timestamp < self.ttl:
                return item
            else:
                del self.cache[key]  # Expired
        return None
    
    def set(self, key: str, value: Any):
        """Cache an item"""
        self.cache[key] = (value, time.time())
    
    def clear(self):
        """Clear cache"""
        self.cache.clear()

# Global cache instance
fact_cache = SimpleCache(ttl_seconds=7200)  # 2 hours
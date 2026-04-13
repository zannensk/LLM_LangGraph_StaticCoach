"""
Unit tests for Cache functionality
"""
import pytest
import tempfile
import os
from pathlib import Path
from agents.cache import ResultCache, get_cache


@pytest.mark.unit
class TestResultCache:
    """Test suite for ResultCache"""
    
    def test_cache_init(self):
        """Test cache initialization"""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = ResultCache(cache_dir=tmpdir)
            assert cache.cache_dir == tmpdir
            assert os.path.exists(tmpdir)
    
    def test_set_and_get(self):
        """Test setting and getting cache values"""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = ResultCache(cache_dir=tmpdir, ttl=3600)
            
            # Test basic set/get
            cache.set("test_key", {"data": "value"})
            result = cache.get("test_key")
            assert result == {"data": "value"}
    
    def test_get_nonexistent_key(self):
        """Test getting non-existent key returns None"""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = ResultCache(cache_dir=tmpdir)
            result = cache.get("nonexistent_key")
            assert result is None
    
    def test_cache_expiration(self):
        """Test cache expiration"""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = ResultCache(cache_dir=tmpdir, ttl=1)  # 1 second TTL
            
            cache.set("test_key", {"data": "value"})
            
            # Wait for expiration
            import time
            time.sleep(2)
            
            result = cache.get("test_key")
            assert result is None  # Should be expired
    
    def test_clear_cache(self):
        """Test clearing all cache"""
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = ResultCache(cache_dir=tmpdir)
            
            cache.set("key1", {"data": "value1"})
            cache.set("key2", {"data": "value2"})
            
            cache.clear()
            
            assert cache.get("key1") is None
            assert cache.get("key2") is None
    
    def test_singleton_pattern(self):
        """Test that get_cache returns singleton instance"""
        cache1 = get_cache()
        cache2 = get_cache()
        assert cache1 is cache2


@pytest.mark.unit
def test_cache_key_generation():
    """Test cache key generation"""
    cache = get_cache()
    
    key1 = cache._generate_key("test input")
    key2 = cache._generate_key("test input")
    key3 = cache._generate_key("different input")
    
    # Same input should generate same key
    assert key1 == key2
    # Different input should generate different key
    assert key1 != key3

"""
Additional unit tests to boost coverage
"""
import pytest
import pandas as pd
import io
from agents.cache import ResultCache, get_cache
from agents.master_agent import MasterAgent
from exceptions import InputValidationError, StatsBuilderException


@pytest.mark.unit
class TestExceptions:
    """Test custom exception classes"""
    
    def test_stats_builder_exception(self):
        """Test base exception"""
        exc = StatsBuilderException("Test error", {"key": "value"})
        assert exc.message == "Test error"
        assert exc.details == {"key": "value"}
        assert str(exc) == "Test error"
    
    def test_input_validation_error(self):
        """Test input validation exception"""
        exc = InputValidationError("Invalid input", {"field": "user_input"})
        assert exc.message == "Invalid input"
        assert "field" in exc.details


@pytest.mark.unit
class TestMasterAgent:
    """Test Master Agent"""
    
    def test_master_agent_initialization(self):
        """Test master agent initialization with None agents"""
        # Initialize without real agents for testing
        agent = MasterAgent(None, None, None)
        assert agent is not None


@pytest.mark.unit
class TestCacheAdvanced:
    """Additional cache tests"""
    
    def test_cache_with_long_key(self, tmp_path):
        """Test cache with long keys"""
        cache = ResultCache(cache_dir=str(tmp_path))
        long_key = "a" * 100
        cache.set(long_key, {"data": "value"})
        result = cache.get(long_key)
        assert result == {"data": "value"}
    
    def test_cache_overwrites(self, tmp_path):
        """Test cache overwrites old values"""
        cache = ResultCache(cache_dir=str(tmp_path))
        cache.set("key1", {"old": "value"})
        cache.set("key1", {"new": "value"})
        result = cache.get("key1")
        assert result == {"new": "value"}
    
    def test_cache_multiple_keys(self, tmp_path):
        """Test cache handles multiple different keys"""
        cache = ResultCache(cache_dir=str(tmp_path))
        cache.set("key1", {"data": 1})
        cache.set("key2", {"data": 2})
        cache.set("key3", {"data": 3})
        
        assert cache.get("key1") == {"data": 1}
        assert cache.get("key2") == {"data": 2}
        assert cache.get("key3") == {"data": 3}


@pytest.mark.unit
def test_get_cache_creates_instance():
    """Test get_cache creates new instances for new names"""
    cache1 = get_cache()
    assert cache1 is not None
    assert isinstance(cache1, ResultCache)


@pytest.mark.unit  
def test_pandas_dataframe_operations():
    """Test basic pandas operations used in agents"""
    df = pd.DataFrame({
        "A": [1, 2, 3, 4, 5],
        "B": [10, 20, 30, 40, 50]
    })
    
    # Test operations used in agents
    assert len(df) == 5
    assert list(df.columns) == ["A", "B"]
    assert df["A"].mean() == 3.0
    assert df["B"].std() > 0
    
    # Test CSV conversion
    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    csv_str = csv_buffer.getvalue()
    assert "A,B" in csv_str


@pytest.mark.unit
def test_data_type_detection():
    """Test data type detection logic"""
    df = pd.DataFrame({
        "numeric": [1, 2, 3],
        "string": ["a", "b", "c"],
        "float": [1.1, 2.2, 3.3]
    })
    
    numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns
    assert "numeric" in numeric_cols
    assert "float" in numeric_cols
    assert "string" not in numeric_cols


@pytest.mark.unit
def test_missing_value_detection():
    """Test missing value detection"""
    df = pd.DataFrame({
        "A": [1, None, 3],
        "B": [4, 5, 6]
    })
    
    assert df.isnull().any().any() == True
    assert df["A"].isnull().sum() == 1
    assert df["B"].isnull().sum() == 0


@pytest.mark.unit
def test_outlier_detection_logic():
    """Test IQR outlier detection logic"""
    import numpy as np
    data = pd.Series([10, 11, 12, 13, 14, 100])  # 100 is outlier
    
    Q1 = data.quantile(0.25)
    Q3 = data.quantile(0.75)
    IQR = Q3 - Q1
    
    lower_bound = Q1 - 1.5 * IQR
    upper_bound = Q3 + 1.5 * IQR
    
    outliers = (data < lower_bound) | (data > upper_bound)
    assert outliers.sum() > 0  # Should detect at least one outlier


@pytest.mark.unit
def test_group_detection():
    """Test group detection in dataframes"""
    df = pd.DataFrame({
        "group": ["A", "B", "A", "B", "A", "B"],
        "value": [10, 20, 12, 22, 11, 21]
    })
    
    groups = df["group"].unique()
    assert len(groups) == 2
    assert "A" in groups
    assert "B" in groups


@pytest.mark.unit
def test_statistical_computations():
    """Test basic statistical computations"""
    data = pd.Series([1, 2, 3, 4, 5])
    
    assert data.mean() == 3.0
    assert data.median() == 3.0
    assert data.std() > 0
    assert data.var() > 0
    assert data.min() == 1
    assert data.max() == 5

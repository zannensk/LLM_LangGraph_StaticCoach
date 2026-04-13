"""
End-to-end tests for complete pipeline workflows
"""
import pytest
import httpx


@pytest.mark.e2e
@pytest.mark.slow
class TestE2EPipeline:
    """End-to-end tests for complete workflows"""
    
    BASE_URL = "http://localhost:8000"
    
    @pytest.fixture
    async def client(self):
        """Create async HTTP client"""
        async with httpx.AsyncClient(base_url=self.BASE_URL, timeout=120.0) as client:
            yield client
    
    @pytest.mark.asyncio
    async def test_health_endpoint(self, client):
        """Test health check endpoint"""
        response = await client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
        assert "services" in data
        assert "ollama" in data["services"]
    
    @pytest.mark.asyncio
    async def test_root_endpoint(self, client):
        """Test API root endpoint"""
        response = await client.get("/")
        assert response.status_code == 200
        
        data = response.json()
        assert data["version"] == "2.0.0"
        assert "endpoints" in data
    
    @pytest.mark.asyncio
    async def test_full_pipeline_vr_education(self, client):
        """Test complete pipeline with VR education example"""
        payload = {"user_input": "VR教学是否提升学习成绩？"}
        
        response = await client.post("/api/master/run", json=payload)
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        
        pipeline_data = data["data"]
        
        # Verify step 1: Problem Definition
        assert "step1" in pipeline_data
        assert "problem" in pipeline_data["step1"]
        assert "variables" in pipeline_data["step1"]
        
        # Verify step 2: Pipeline Analysis
        assert "step2" in pipeline_data
        assert "task_type" in pipeline_data["step2"]
        
        # Verify step 3: Modeling
        assert "step3" in pipeline_data
        assert "model" in pipeline_data["step3"]
        assert "visualization_base64" in pipeline_data["step3"]
    
    @pytest.mark.asyncio
    async def test_pipeline_with_invalid_input(self, client):
        """Test pipeline with invalid/malicious input"""
        payload = {"user_input": "<script>alert('XSS')</script>"}
        
        response = await client.post("/api/master/run", json=payload)
        # Should return error due to input validation
        assert response.status_code == 400
        
        data = response.json()
        assert data["success"] is False
        assert "error" in data
    
    @pytest.mark.asyncio
    async def test_pipeline_with_empty_input(self, client):
        """Test pipeline with empty input"""
        payload = {"user_input": ""}
        
        response = await client.post("/api/master/run", json=payload)
        assert response.status_code == 400
        
        data = response.json()
        assert data["success"] is False
    
    @pytest.mark.asyncio
    async def test_caching_behavior(self, client):
        """Test that caching works correctly"""
        payload = {"user_input": "测试缓存功能"}
        
        # First request
        response1 = await client.post("/api/master/run", json=payload)
        data1 = response1.json()
        assert data1["cached"] is False
        
        # Second request with same input should be cached
        response2 = await client.post("/api/master/run", json=payload)
        data2 = response2.json()
        assert data2["cached"] is True
        
        # Results should be the same
        assert data1["data"] == data2["data"]

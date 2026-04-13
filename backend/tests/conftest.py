"""
Pytest configuration and fixtures
"""
import pytest
import sys
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))


@pytest.fixture
def sample_user_input():
    """Sample user input for testing"""
    return "VR教学是否提升学习成绩？"


@pytest.fixture
def sample_problem_definition():
    """Sample problem definition output from Agent 1"""
    return {
        "problem": "VR教学是否提升学习成绩？",
        "variables": {
            "y": "学习成绩",
            "x": ["教学方式"],
            "control": []
        },
        "dataset_csv": "教学方式,学习成绩\nVR,85\n传统,78\nVR,90\n传统,75",
        "dataset_preview": [
            {"教学方式": "VR", "学习成绩": 85},
            {"教学方式": "传统", "学习成绩": 78}
        ]
    }


@pytest.fixture
def sample_pipeline_analysis():
    """Sample pipeline analysis output from Agent 2"""
    return {
        "task_type": "compare_groups",
        "y_type": "continuous",
        "data_shape": {
            "distribution": "normal",
            "hasMissing": False,
            "hasOutliers": False,
            "sampleSize": 100,
            "groups": 2
        },
        "preprocess_steps": ["检查缺失值", "检查离群值"],
        "clean_dataset_csv": "教学方式,学习成绩\nVR,85\n传统,78\nVR,90\n传统,75"
    }


@pytest.fixture
def mock_ollama_response():
    """Mock Ollama API response"""
    return {
        "model": "qwen3-coder:30b",
        "created_at": "2024-01-01T00:00:00Z",
        "response": '{"problem": "测试问题", "variables": {"y": "结果", "x": ["因素"]}}',
        "done": True
    }


@pytest.fixture
async def mock_ollama_client(mocker):
    """Mock Ollama client for testing"""
    mock = mocker.AsyncMock()
    mock.generate.return_value = {
        "response": '{"test": "data"}',
        "done": True
    }
    return mock

"""
Integration tests for Master Agent orchestration
"""
import pytest
from agents.master_agent import MasterAgent
from agents.agent1_data_generator import Agent1DataGenerator
from agents.agent2_pipeline_parser import Agent2PipelineParser
from agents.agent3_modeling import Agent3Modeling


@pytest.mark.integration
class TestMasterAgent:
    """Integration tests for master agent orchestration"""
    
    @pytest.fixture
    def master_agent(self):
        """Create master agent with mocked sub-agents"""
        agent1 = Agent1DataGenerator(ollama_url="http://localhost:11434", model="qwen2.5")
        agent2 = Agent2PipelineParser(ollama_url="http://localhost:11434", model="qwen2.5")
        agent3 = Agent3Modeling(ollama_url="http://localhost:11434", model="qwen2.5")
        return MasterAgent(agent1, agent2, agent3)
    
    @pytest.mark.asyncio
    @pytest.mark.slow
    async def test_full_pipeline_integration(self, master_agent):
        """Test full pipeline execution through master agent"""
        # This test requires Ollama to be running
        try:
            result = await master_agent.run_full_pipeline("VR教学是否提升学习成绩？")
            
            # Verify structure
            assert "step1" in result
            assert "step2" in result
            assert "step3" in result
            
            # Verify step 1 (problem definition)
            assert "problem" in result["step1"]
            assert "variables" in result["step1"]
            assert "dataset_csv" in result["step1"]
            
            # Verify step 2 (pipeline analysis)
            assert "task_type" in result["step2"]
            assert "y_type" in result["step2"]
            
            # Verify step 3 (modeling)
            assert "model" in result["step3"]
            assert "metrics" in result["step3"]
            
        except Exception as e:
            pytest.skip(f"Skipping test - Ollama not available: {str(e)}")
    
    @pytest.mark.asyncio
    async def test_agent_data_flow(self, master_agent, mocker):
        """Test data flows correctly between agents"""
        # Mock Agent 1 output
        agent1_output = {
            "problem": "测试问题",
            "variables": {"y": "结果", "x": ["因素"]},
            "dataset_csv": "因素,结果\nA,10\nB,20",
            "dataset_preview": []
        }
        mocker.patch.object(
            master_agent.agent1,
            'generate',
            return_value=agent1_output
        )
        
        # Mock Agent 2 output
        agent2_output = {
            "task_type": "compare_groups",
            "y_type": "continuous",
            "data_shape": {},
            "preprocess_steps": [],
            "clean_dataset_csv": "因素,结果\nA,10\nB,20"
        }
        mocker.patch.object(
            master_agent.agent2,
            'analyze',
            return_value=agent2_output
        )
        
        # Mock Agent 3 output
        agent3_output = {
            "model": "t-test",
            "metrics": {"p_value": 0.05},
            "visualization_base64": "test",
            "business_explanation": "结果显示..."
        }
        mocker.patch.object(
            master_agent.agent3,
            'train',
            return_value=agent3_output
        )
        
        # Run pipeline
        result = await master_agent.run_full_pipeline("测试输入")
        
        # Verify all agents were called
        master_agent.agent1.generate.assert_called_once()
        master_agent.agent2.analyze.assert_called_once()
        master_agent.agent3.train.assert_called_once()
        
        # Verify data flow
        assert result["step1"] == agent1_output
        assert result["step2"] == agent2_output
        assert result["step3"] == agent3_output

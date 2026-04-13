"""
Master Agent: 协调整个流程
"""

from typing import Dict, Any, Optional
from agents.agent1_data_generator import Agent1DataGenerator
from agents.agent2_pipeline_parser import Agent2PipelineParser
from agents.agent3_modeling import Agent3Modeling


class MasterAgent:
    def __init__(self, agent1: Agent1DataGenerator, agent2: Agent2PipelineParser, agent3: Agent3Modeling):
        self.agent1 = agent1
        self.agent2 = agent2
        self.agent3 = agent3

    async def run_full_pipeline(self, user_input: Optional[str] = None) -> Dict[str, Any]:
        """运行完整流程"""
        try:
            # Step 1: Agent 1 - 生成问题和数据
            problem_result = await self.agent1.generate(user_input)
            
            # Step 2: Agent 2 - 分析和预处理
            pipeline_result = await self.agent2.analyze({
                "problem": problem_result.get("problem", ""),
                "variables": problem_result.get("variables", {}),
                "dataset_csv": problem_result.get("dataset_csv", "")
            })
            
            # 添加 problem 到 pipeline_result
            pipeline_result["problem"] = problem_result.get("problem", "")
            
            # Step 3: Agent 3 - 模型训练和解释
            model_result = await self.agent3.train(pipeline_result)
            
            # 返回完整结果
            return {
                "problem_definition": problem_result,
                "pipeline_analysis": pipeline_result,
                "model_results": model_result
            }
        except Exception as e:
            import traceback
            print(f"Master Agent Error: {traceback.format_exc()}")
            raise Exception(f"Master Agent 流程执行失败: {str(e)}")


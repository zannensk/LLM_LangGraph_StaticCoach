"""
Agent 1: Problem & Synthetic Data Generator
生成问题定义和模拟数据
"""

import json
import csv
import io
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional
import httpx
import traceback


class Agent1DataGenerator:
    def __init__(self, ollama_url: str = "http://localhost:11434", model: str = "qwen2.5"):
        self.ollama_url = ollama_url
        self.model = model
        # 优化：使用连接池，复用HTTP连接
        self.client = httpx.AsyncClient(
            timeout=60.0, 
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=20)
        )

    async def call_ollama(self, prompt: str) -> str:
        """调用 Ollama API（使用连接池）"""
        try:
            response = await self.client.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                }
            )
            if response.status_code == 200:
                result = response.json()
                return result.get("response", "")
            else:
                raise Exception(f"Ollama API error: {response.status_code}")
        except Exception as e:
            print(f"Ollama call failed: {e}")
            return ""
    
    async def call_ollama_batch(self, prompts: list) -> list:
        """批量并行调用 Ollama API"""
        import asyncio
        tasks = [self.call_ollama(prompt) for prompt in prompts]
        return await asyncio.gather(*tasks, return_exceptions=True)

    async def _parse_problem_with_llm(self, user_input: str) -> tuple:
        """使用LLM解析问题（更通用的方法）"""
        prompt = f"""你是统计分析问题解析专家。请分析以下研究问题，识别变量和问题类型。

研究问题：{user_input}

请返回 JSON 格式：
{{
  "problem_type": "比较差异/预测/相关关系/因果推断/潜变量",
  "variables": {{
    "y": "因变量名称",
    "x": ["自变量1", "自变量2", ...],
    "control": ["控制变量1", ...]
  }},
  "data_structure": {{
    "is_factorial": true/false,
    "factor_levels": {{
      "因子1名称": ["水平1", "水平2"],
      "因子2名称": ["水平1", "水平2"]
    }},
    "y_type": "continuous/binary/multiclass/count/ordinal/time_series",
    "x_types": {{
      "变量名": "continuous/binary/categorical"
    }}
  }}
}}

要求：
1. 仔细阅读问题，识别所有提到的变量
2. 判断问题类型（比较差异/预测/相关关系等）
3. 如果是因子设计（2x2, 2x2x2等），设置is_factorial为true并列出因子水平
4. 推断Y变量和X变量的类型

只返回JSON，不要其他文字。"""
        
        try:
            print(f"Agent1: Calling LLM to parse problem (fallback)...")
            llm_response = await self.call_ollama(prompt)
            if llm_response:
                json_start = llm_response.find("{")
                json_end = llm_response.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = llm_response[json_start:json_end]
                    parsed = json.loads(json_str)
                    problem_type = parsed.get("problem_type", "比较差异")
                    variables = parsed.get("variables", {})
                    data_structure = parsed.get("data_structure", {})
                    print(f"Agent1: ✅ LLM fallback parsed - problem_type: {problem_type}, variables: {variables}")
                    return variables, problem_type, data_structure
        except Exception as e:
            print(f"Agent1: LLM fallback parsing failed: {e}")
        
        # 最终fallback：最简单的默认值
        return {
            "y": "outcome",
            "x": ["group"],
            "control": []
        }, "比较差异", {"is_factorial": False}
    
    def _parse_problem_fallback(self, user_input: str) -> tuple:
        """简单的fallback方法（仅作为最后手段）"""
        return {
            "y": "outcome",
            "x": ["group"],
            "control": []
        }, "比较差异", {"is_factorial": False}
    
    async def _infer_factor_levels_with_llm(self, factor_name: str, user_input: str) -> list:
        """使用LLM推断因子水平"""
        prompt = f"""你是统计分析专家。请根据研究问题和因子名称推断合理的因子水平。

研究问题：{user_input}
因子名称：{factor_name}

请返回 JSON 格式：
{{
  "levels": ["水平1", "水平2", ...],
  "reason": "为什么选择这些水平"
}}

只返回JSON，不要其他文字。"""
        
        try:
            llm_response = await self.call_ollama(prompt)
            if llm_response:
                json_start = llm_response.find("{")
                json_end = llm_response.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = llm_response[json_start:json_end]
                    parsed = json.loads(json_str)
                    levels = parsed.get("levels", ["水平1", "水平2"])
                    return levels
        except:
            pass
        
        return ["水平1", "水平2"]
    
    def _infer_factor_levels(self, factor_name: str, user_input: str) -> list:
        """简单的因子水平推断（fallback）"""
        return ["水平1", "水平2"]

    def _calculate_mean_for_combo(self, combo: Dict[str, str], factors_with_levels: list, user_input: str, y_var: str) -> float:
        """根据因子组合计算合理的均值"""
        base_mean = 70.0
        
        for factor_info in factors_with_levels:
            factor_name = factor_info["name"]
            level = combo.get(factor_name, "")
            
            if "ar" in factor_name.lower() or "vr" in factor_name.lower():
                if level in ["VR", "AR", "是", "实验组"]:
                    base_mean -= 5
                else:
                    base_mean += 5
            elif "经验" in factor_name.lower():
                if level == "老手":
                    base_mean -= 10
                else:
                    base_mean += 10
        
        base_mean += np.random.uniform(-5, 5)
        
        if "time" in y_var.lower() or "时间" in y_var:
            return np.clip(base_mean, 60, 120)
        else:
            return np.clip(base_mean, 50, 90)

    async def _generate_prediction_data_with_llm(self, user_input: str, variables: Dict[str, Any], data_structure: Dict[str, Any], n_samples: int) -> pd.DataFrame:
        """使用LLM决定预测问题的数据生成策略"""
        y_var = variables.get("y", "outcome")
        x_vars = variables.get("x", [])
        y_type = data_structure.get("y_type", "binary")
        x_types = data_structure.get("x_types", {})
        
        prompt = f"""你是数据生成专家。请为以下预测问题设计数据生成策略。

研究问题：{user_input}
Y变量：{y_var} (类型: {y_type})
X变量：{', '.join(x_vars)}

请返回 JSON 格式的数据生成策略：
{{
  "variables": {{
    "变量名": {{
      "type": "continuous/binary/categorical",
      "distribution": "normal/uniform/binomial/categorical",
      "parameters": {{"mean": 0, "std": 1, "min": 0, "max": 100, "levels": []}},
      "range": [最小值, 最大值]
    }}
  }},
  "relationships": {{
    "y_var": "Y变量名",
    "formula": "描述Y变量如何依赖于X变量（例如：logit = -2 + 0.3*age_normalized + 0.5*salary_effect）"
  }}
}}

要求：
1. 为每个变量指定类型、分布和参数
2. 确保数值范围合理（年龄18-65，薪资合理范围等）
3. 定义Y变量与X变量的关系

只返回JSON，不要其他文字。"""
        
        try:
            print(f"Agent1: Calling LLM to design prediction data generation strategy...")
            llm_response = await self.call_ollama(prompt)
            if llm_response:
                json_start = llm_response.find("{")
                json_end = llm_response.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = llm_response[json_start:json_end]
                    strategy = json.loads(json_str)
                    return self._execute_data_generation_strategy(strategy, n_samples)
        except Exception as e:
            print(f"Agent1: LLM data generation strategy failed: {e}")
        
        # Fallback: 简单的通用数据生成
        return self._generate_simple_prediction_data(variables, n_samples)
    
    def _execute_data_generation_strategy(self, strategy: Dict[str, Any], n_samples: int) -> pd.DataFrame:
        """执行LLM设计的数据生成策略"""
        data_dict = {}
        var_configs = strategy.get("variables", {})
        
        # 生成X变量
        for var_name, config in var_configs.items():
            var_type = config.get("type", "continuous")
            distribution = config.get("distribution", "normal")
            params = config.get("parameters", {})
            var_range = config.get("range", [0, 100])
            
            if var_type == "binary":
                data_dict[var_name] = np.random.binomial(1, params.get("prob", 0.5), n_samples)
            elif var_type == "categorical":
                levels = params.get("levels", ["A", "B"])
                data_dict[var_name] = np.random.choice(levels, n_samples)
            elif distribution == "normal":
                mean = params.get("mean", 50)
                std = params.get("std", 15)
                data_dict[var_name] = np.clip(np.random.normal(mean, std, n_samples), var_range[0], var_range[1])
            elif distribution == "uniform":
                data_dict[var_name] = np.random.uniform(var_range[0], var_range[1], n_samples)
            else:
                data_dict[var_name] = np.random.normal(50, 15, n_samples)
        
        # 生成Y变量（基于关系）
        relationships = strategy.get("relationships", {})
        y_var = relationships.get("y_var", list(var_configs.keys())[-1] if var_configs else "outcome")
        
        # 简单的逻辑：如果Y是二分类，使用逻辑回归概率
        y_config = var_configs.get(y_var, {})
        if y_config.get("type") == "binary":
            # 计算logit（简化版）
            logit = -2.0
            for x_var in data_dict.keys():
                if x_var != y_var:
                    x_val = data_dict[x_var]
                    if x_var in var_configs and var_configs[x_var].get("type") == "continuous":
                        # 标准化
                        x_mean = np.mean(x_val)
                        x_std = np.std(x_val)
                        if x_std > 0:
                            logit += (x_val - x_mean) / x_std * 0.3
            prob = 1 / (1 + np.exp(-logit))
            data_dict[y_var] = np.random.binomial(1, prob, n_samples).astype(int)
        else:
            # 连续变量：简单的线性关系
            data_dict[y_var] = np.random.normal(50, 15, n_samples)
        
        return pd.DataFrame(data_dict)
    
    def _generate_simple_prediction_data(self, variables: Dict[str, Any], n_samples: int) -> pd.DataFrame:
        """简单的预测数据生成（fallback）"""
        data_dict = {}
        x_vars = variables.get("x", [])
        y_var = variables.get("y", "outcome")
        
        for x_var in x_vars:
            data_dict[x_var] = np.random.normal(50, 15, n_samples)
        
        data_dict[y_var] = np.random.choice([0, 1], n_samples)
        return pd.DataFrame(data_dict)

    async def generate_data_with_llm(self, problem_type: str, user_input: str = "", variables: Dict[str, Any] = None, data_structure: Dict[str, Any] = None, n_samples: int = 100) -> pd.DataFrame:
        """使用LLM生成模拟数据 - 支持任意因子设计（2x2, 2x2x2, 3x3等）"""
        if variables is None:
            variables = {}
        if data_structure is None:
            data_structure = {}
        
        y_var = variables.get("y", "outcome")
        x_vars = variables.get("x", [])
        is_factorial = data_structure.get("is_factorial", False)
        factor_levels = data_structure.get("factor_levels", {})
        
        # 构建通用的数据生成prompt，支持任意数量的因子
        if is_factorial and len(x_vars) >= 2:
            # 多因子设计（2x2, 2x2x2, 3x3等）
            factors_info = []
            total_combinations = 1
            for i, factor_name in enumerate(x_vars):
                levels = factor_levels.get(factor_name, ["水平1", "水平2"])
                factors_info.append(f"- 因子{i+1}：{factor_name}，水平：{levels}")
                total_combinations *= len(levels)
            
            factors_str = "\n".join(factors_info)
            column_names = ",".join(x_vars + [y_var])
            
            prompt = f"""你是数据生成专家。请为以下研究问题生成模拟数据。

研究问题：{user_input}

变量定义：
- Y变量（因变量）：{y_var}
{factors_str}

这是一个 {len(x_vars)} 因子设计，共有 {total_combinations} 个组合。

要求：
1. 生成 {n_samples} 行数据
2. 数据格式：CSV格式，列名为 {column_names}
3. 确保所有 {total_combinations} 个组合的样本量大致相等（每个组合约 {n_samples // total_combinations} 个样本）
4. Y变量的数值应该符合研究问题的逻辑
5. 不同组合的Y变量均值应该有合理的差异（体现因子效应和交互效应）
6. 数据应该符合统计假设（正态分布、方差齐性等）

只返回CSV数据，不要其他解释。第一行是列名，从第二行开始是数据。"""
        elif problem_type == "预测" or "预测" in problem_type:
            # 预测问题：多特征预测
            column_names = ",".join(x_vars + [y_var])
            prompt = f"""你是数据生成专家。请为以下预测问题生成模拟数据。

研究问题：{user_input}

变量定义：
- Y变量（因变量/目标变量）：{y_var}
- X变量（特征变量）：{', '.join(x_vars)}

要求：
1. 生成 {n_samples} 行数据
2. 数据格式：CSV格式，列名为 {column_names}
3. 确保所有变量都包含在数据中
4. Y变量如果是二分类（0/1），应该生成0和1的值
5. X变量的数值应该符合逻辑
6. 不同X变量组合应该导致不同的Y变量概率（体现预测关系）

只返回CSV数据，不要其他解释。第一行是列名，从第二行开始是数据。"""
        elif len(x_vars) == 1:
            # 单因子设计
            group_var = x_vars[0]
            prompt = f"""你是数据生成专家。请为以下研究问题生成模拟数据。

研究问题：{user_input}

变量定义：
- Y变量（因变量）：{y_var}
- 分组变量：{group_var}

要求：
1. 生成 {n_samples} 行数据
2. 数据格式：CSV格式，列名为 {group_var},{y_var}
3. Y变量的数值应该符合研究问题的逻辑
4. 不同组的Y变量均值应该有合理的差异

只返回CSV数据，不要其他解释。第一行是列名，从第二行开始是数据。"""
        else:
            # 没有因子，只有Y变量（单样本设计）
            prompt = f"""你是数据生成专家。请为以下研究问题生成模拟数据。

研究问题：{user_input}

变量定义：
- Y变量（因变量）：{y_var}

要求：
1. 生成 {n_samples} 行数据
2. 数据格式：CSV格式，列名为 {y_var}
3. Y变量的数值应该符合研究问题的逻辑

只返回CSV数据，不要其他解释。第一行是列名，从第二行开始是数据。"""
        
        try:
            print(f"Agent1: Calling LLM to generate data...")
            llm_response = await self.call_ollama(prompt)
            print(f"Agent1: LLM data generation response length: {len(llm_response) if llm_response else 0}")
            
            if llm_response:
                # 尝试解析CSV
                lines = llm_response.strip().split('\n')
                csv_start = 0
                for i, line in enumerate(lines):
                    line_lower = line.lower()
                    has_y_var = y_var.lower() in line_lower
                    has_all_factors = True
                    if is_factorial and len(x_vars) >= 2:
                        for x_var in x_vars:
                            if x_var.lower() not in line_lower:
                                has_all_factors = False
                                break
                        if has_y_var and has_all_factors:
                            csv_start = i
                            break
                    elif len(x_vars) > 0:
                        if has_y_var and (x_vars[0].lower() in line_lower or 'group' in line_lower):
                            csv_start = i
                            break
                    else:
                        if has_y_var:
                            csv_start = i
                            break
                
                csv_content = '\n'.join(lines[csv_start:])
                try:
                    df = pd.read_csv(io.StringIO(csv_content))
                    expected_cols = len(x_vars) + 1
                    if len(df.columns) != expected_cols:
                        print(f"[WARNING] LLM generated {len(df.columns)} columns, expected {expected_cols}. Columns: {list(df.columns)}")
                        actual_cols_lower = [col.lower() for col in df.columns]
                        missing_cols = []
                        for x_var in x_vars:
                            if x_var.lower() not in actual_cols_lower:
                                missing_cols.append(x_var)
                        if y_var.lower() not in actual_cols_lower:
                            missing_cols.append(y_var)
                        
                        if missing_cols:
                            print(f"[WARNING] Missing columns: {missing_cols}")
                            raise ValueError(f"Column count/name mismatch: got {len(df.columns)} columns, missing: {missing_cols}")
                    
                    print(f"Agent1: ✅ Generated data with LLM: {len(df)} rows, columns: {list(df.columns)}")
                    return df
                except Exception as parse_error:
                    print(f"Agent1: Failed to parse LLM CSV response: {parse_error}")
                    print(f"Agent1: CSV content preview: {csv_content[:500]}")
                    raise ValueError("Failed to parse LLM CSV")
            else:
                print(f"Agent1: LLM returned empty response, using fallback")
                raise ValueError("Empty LLM response")
        except Exception as e:
            print(f"Agent1: LLM data generation failed: {e}")
            print(f"Agent1: Using fallback data generation")
            return self.generate_synthetic_data_fallback(problem_type, user_input, variables, data_structure, n_samples)
    
    async def _generate_data_via_llm_schema(self, user_input: str, variables: Dict[str, Any], problem_type: str, n_samples: int = 100) -> pd.DataFrame:
        """当直接CSV生成失败时，请LLM给出schema，再本地合成，尽量减少硬编码。"""
        try:
            y_var = variables.get("y", "outcome")
            x_vars = variables.get("x", [])
            schema_prompt = f"""你是数据生成专家。请先给出数据模式(schema)，系统将据此本地生成数据。

研究问题：{user_input}
问题类型：{problem_type}
变量：
- 因变量(Y)：{y_var}
- 自变量(X)：{', '.join(x_vars) if x_vars else '无'}

请只返回 JSON，包含每列的类型和范围：
{{
  "columns": [
    {{"name": "列名", "type": "numeric/categorical/binary", "min": 0, "max": 1, "mean": 0, "std": 1, "levels": ["A","B"] }}
  ]
}}
如果是分类/分组，请给出 levels；数值请给出大致 min/max/mean/std。
只返回JSON，不要其他文字。"""

            print("Agent1: Requesting LLM schema for local synthesis...")
            schema_resp = await self.call_ollama(schema_prompt)
            print(f"Agent1: LLM schema response length: {len(schema_resp) if schema_resp else 0}")
            if not schema_resp:
                raise ValueError("Empty schema response")

            json_start = schema_resp.find("{")
            json_end = schema_resp.rfind("}") + 1
            if json_start < 0 or json_end <= json_start:
                raise ValueError("Schema JSON not found")

            schema = json.loads(schema_resp[json_start:json_end])
            cols = schema.get("columns", [])
            if not cols:
                raise ValueError("Schema columns empty")

            data = {}
            for col in cols:
                name = col.get("name", "col")
                ctype = col.get("type", "numeric")
                if ctype in ("categorical", "binary"):
                    levels = col.get("levels", ["A", "B"])
                    data[name] = np.random.choice(levels, n_samples)
                else:
                    mean = float(col.get("mean", 50))
                    std = float(col.get("std", 10))
                    min_v = float(col.get("min", mean - 3 * std))
                    max_v = float(col.get("max", mean + 3 * std))
                    vals = np.random.normal(mean, std, n_samples)
                    vals = np.clip(vals, min_v, max_v)
                    data[name] = vals

            df = pd.DataFrame(data)
            print(f"Agent1: ✅ Synthesized data via schema: {df.shape}")
            return df
        except Exception as e:
            print(f"Agent1: Schema-based synthesis failed: {e}")
            return pd.DataFrame()
    
    async def _review_schema_with_agent(self, schema: Dict[str, Any], user_input: str, variables: Dict[str, Any], problem_type: str) -> tuple:
        """
        Use LLM as Schema Reviewer Agent to validate schema consistency.
        Returns: (is_valid, feedback, revised_schema)
        """
        try:
            y_var = variables.get("y", "outcome")
            x_vars = variables.get("x", [])
            
            review_prompt = f"""你是数据模式审查专家（Schema Reviewer Agent）。请检查以下数据模式(schema)的一致性和合理性。

研究问题：{user_input}
问题类型：{problem_type}
识别的变量：
- 因变量(Y)：{y_var}
- 自变量(X)：{', '.join(x_vars) if x_vars else '无'}

生成的Schema：
{json.dumps(schema, ensure_ascii=False, indent=2)}

请检查：
1. Schema中的列名是否与识别的变量一致？
2. 数据类型是否适合问题类型？（例如：预测问题应该有特征列，比较问题应该有分组列）
3. 数值范围/分类水平是否符合实际场景？（例如：年龄18-65，薪资合理范围等）
4. 样本量建议是否合理？
5. 是否缺少必要的列或包含不必要的列？

请返回 JSON 格式：
{{
  "is_valid": true/false,
  "issues": [
    {{
      "severity": "critical/warning",
      "column": "列名",
      "issue": "问题描述",
      "suggestion": "修改建议"
    }}
  ],
  "needs_revision": true/false,
  "revised_schema": {{
    "columns": [
      {{"name": "列名", "type": "numeric/categorical/binary", "min": 0, "max": 1, "mean": 0, "std": 1, "levels": ["A","B"] }}
    ]
  }}
}}

只返回JSON，不要其他文字。"""
            
            print(f"Agent1: Schema Reviewer Agent validating schema...")
            llm_response = await self.call_ollama(review_prompt)
            print(f"Agent1: Schema Reviewer response length: {len(llm_response) if llm_response else 0}")
            
            if llm_response:
                json_start = llm_response.find("{")
                json_end = llm_response.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    review_result = json.loads(llm_response[json_start:json_end])
                    
                    is_valid = review_result.get("is_valid", True)
                    issues = review_result.get("issues", [])
                    needs_revision = review_result.get("needs_revision", False)
                    revised_schema = review_result.get("revised_schema", schema)
                    
                    # Format feedback
                    feedback = []
                    for issue in issues:
                        severity = issue.get("severity", "warning")
                        column = issue.get("column", "")
                        description = issue.get("issue", "")
                        suggestion = issue.get("suggestion", "")
                        
                        issue_text = f"[{severity.upper()}] {column}: {description}"
                        if suggestion:
                            issue_text += f" 建议: {suggestion}"
                        feedback.append(issue_text)
                    
                    print(f"Agent1: ✅ Schema Reviewer completed - Valid: {is_valid}, Issues: {len(feedback)}, Needs Revision: {needs_revision}")
                    return is_valid, "\n".join(feedback), revised_schema
        
        except Exception as e:
            print(f"Agent1: Schema Reviewer Agent failed: {e}")
            import traceback
            traceback.print_exc()
        
        # Fallback: assume schema is valid
        return True, "", schema


    def generate_synthetic_data_fallback(self, problem_type: str, user_input: str = "", variables: Dict[str, Any] = None, data_structure: Dict[str, Any] = None, n_samples: int = 100) -> pd.DataFrame:
        """生成模拟数据 - 通用fallback生成器"""
        import hashlib
        seed = int(hashlib.md5((user_input + problem_type).encode()).hexdigest()[:8], 16) % (2**31)
        np.random.seed(seed)
        print(f"Generating data with seed: {seed} for problem: {user_input[:50]}")
        
        if variables is None:
            variables = {}
        if data_structure is None:
            data_structure = {}
        
        y_var = variables.get("y", "outcome")
        x_vars = variables.get("x", [])
        is_factorial = data_structure.get("is_factorial", False)
        factor_levels = data_structure.get("factor_levels", {})
        
        if "预测" in problem_type:
            return self._generate_simple_prediction_data(variables, n_samples)
        
        if "比较" in problem_type or "差异" in problem_type:
            if is_factorial and len(x_vars) >= 2:
                print(f"Generating factorial design data with factors: {x_vars}")
                factor1_name = x_vars[0]
                factor2_name = x_vars[1]
                
                factor1_levels = factor_levels.get(factor1_name, ["水平1", "水平2"])
                factor2_levels = factor_levels.get(factor2_name, ["水平1", "水平2"])
                
                data_rows = []
                for f1 in factor1_levels:
                    for f2 in factor2_levels:
                        n_per_group = max(n_samples // (len(factor1_levels) * len(factor2_levels)), 10)
                        mean_val = np.random.uniform(70, 90)
                        values = np.random.normal(mean_val, np.random.uniform(8, 15), n_per_group)
                        
                        for val in values:
                            row = {factor1_name: f1, factor2_name: f2, y_var: max(0, val)}
                            data_rows.append(row)
                
                df = pd.DataFrame(data_rows)
                if "time" in y_var.lower() or "时间" in y_var:
                    df[y_var] = np.clip(df[y_var], 50, 500)
                else:
                    df[y_var] = np.clip(df[y_var], 0, 100)
                
                print(f"Generated factorial data: {len(df)} rows, columns: {list(df.columns)}")
                return df
            
            else:
                group_names = ["实验组", "对照组"]
                group = np.random.choice(group_names, n_samples)
                group1_mean = np.random.uniform(70, 90)
                group2_mean = group1_mean - np.random.uniform(3, 15)
                
                if "time" in y_var.lower() or "时间" in y_var:
                    values = np.where(
                        group == group_names[0],
                        np.random.normal(group1_mean, np.random.uniform(10, 20), n_samples),
                        np.random.normal(group2_mean, np.random.uniform(10, 20), n_samples)
                    )
                    values = np.clip(values, 50, 500)
                else:
                    values = np.where(
                        group == group_names[0],
                        np.random.normal(group1_mean, np.random.uniform(8, 12), n_samples),
                        np.random.normal(group2_mean, np.random.uniform(8, 12), n_samples)
                    )
                    values = np.clip(values, 0, 100)
                
                return pd.DataFrame({
                    "group": group,
                    y_var: values
                })
        
        elif "相关" in problem_type or "关系" in problem_type:
            x = np.random.normal(50, 15, n_samples)
            y = 2 * x + np.random.normal(0, 10, n_samples)
            return pd.DataFrame({
                "x": x,
                "y": y
            })
        
        else:
            group = np.random.choice(["A", "B"], n_samples)
            value = np.random.normal(50, 15, n_samples)
            return pd.DataFrame({
                "group": group,
                "value": value
            })

    async def generate(self, user_input: Optional[str] = None) -> Dict[str, Any]:
        """生成问题定义和模拟数据"""
        try:
            if not user_input:
                user_input = "VR 教学是否提升学习成绩？"
            
            prompt = f"""你是 Data Generator Agent。
任务：
1. 读取用户的问题：{user_input}
2. 识别其中的变量（Y、X、控制变量）
3. 判断这是什么类型的统计分析问题（比较差异/预测/相关关系/因果推断）
4. 判断是否是因子设计（2x2, 2x2x2等）

请返回 JSON 格式：
{{
  "problem": "问题描述",
  "variables": {{
    "y": "因变量名称",
    "x": ["自变量1", "自变量2"],
    "control": ["控制变量1"]
  }},
  "problem_type": "比较差异/预测/相关关系/因果推断",
  "data_structure": {{
    "is_factorial": true/false,
    "factor_levels": {{
      "因子1名称": ["水平1", "水平2"],
      "因子2名称": ["水平1", "水平2"]
    }}
  }}
}}

注意：
- 如果问题涉及多个因子（例如：VR使用 × 经验水平），is_factorial 应该为 true
- factor_levels 应该包含每个因子的所有水平
- 如果是单因子设计（只有一组比较），is_factorial 应该为 false"""

            problem_type = "比较差异"
            variables = {}
            data_structure = {}

            try:
                print(f"Agent1: Calling Ollama to parse problem: {user_input[:100]}...")
                llm_response = await self.call_ollama(prompt)
                print(f"Agent1: Ollama response length: {len(llm_response) if llm_response else 0}")
                if llm_response:
                    json_start = llm_response.find("{")
                    json_end = llm_response.rfind("}") + 1
                    if json_start >= 0 and json_end > json_start:
                        json_str = llm_response[json_start:json_end]
                        parsed = json.loads(json_str)
                        problem_type = parsed.get("problem_type", "比较差异")
                        variables = parsed.get("variables", {})
                        data_structure = parsed.get("data_structure", {})
                        
                        # 如果LLM没有返回data_structure，或者data_structure为空，根据variables自动推断
                        x_vars = variables.get("x", [])
                        if not data_structure or not data_structure.get("is_factorial"):
                            if len(x_vars) >= 2:
                                data_structure = {
                                    "is_factorial": True,
                                    "factor_levels": {}
                                }
                                for x_var in x_vars:
                                    levels = await self._infer_factor_levels_with_llm(x_var, user_input)
                                    data_structure["factor_levels"][x_var] = levels
                                print(f"Agent1: Auto-detected factorial design: {len(x_vars)} factors")
                        
                        print(f"Agent1: ✅ Parsed from LLM - problem_type: {problem_type}, variables: {variables}, data_structure: {data_structure}")
                    else:
                        print(f"Agent1: No JSON found in response, using fallback")
                        raise ValueError("No JSON in response")
                else:
                    print(f"Agent1: Empty LLM response, using fallback")
                    raise ValueError("Empty response")
            except Exception as e:
                print(f"Agent1: Ollama parsing failed: {e}")
                print(f"Agent1: Using LLM fallback for: {user_input}")
                variables, problem_type, data_structure = await self._parse_problem_with_llm(user_input)

            # 优先：schema 驱动（LLM 给 schema，本地合成，减少硬编码）
            # 使用 Schema Reviewer Agent 验证和改进 schema
            max_schema_retries = 2
            schema_retry_count = 0
            df = pd.DataFrame()
            
            while schema_retry_count < max_schema_retries and (df is None or df.empty):
                # Step 1: Generate schema
                df_schema = await self._generate_data_via_llm_schema(user_input, variables, problem_type)
                
                if df_schema is not None and not df_schema.empty:
                    # Step 2: Review schema with Schema Reviewer Agent
                    # Extract schema from the generated dataframe for review
                    generated_schema = {
                        "columns": [
                            {
                                "name": col,
                                "type": "numeric" if df_schema[col].dtype in [np.number] else "categorical",
                                "min": float(df_schema[col].min()) if df_schema[col].dtype in [np.number] else None,
                                "max": float(df_schema[col].max()) if df_schema[col].dtype in [np.number] else None,
                                "mean": float(df_schema[col].mean()) if df_schema[col].dtype in [np.number] else None,
                                "std": float(df_schema[col].std()) if df_schema[col].dtype in [np.number] else None,
                                "levels": df_schema[col].unique().tolist() if df_schema[col].dtype not in [np.number] else None
                            }
                            for col in df_schema.columns
                        ]
                    }
                    
                    is_valid, feedback, revised_schema = await self._review_schema_with_agent(
                        generated_schema, user_input, variables, problem_type
                    )
                    
                    if is_valid or schema_retry_count >= max_schema_retries - 1:
                        # Schema is valid or we've exhausted retries
                        df = df_schema
                        print(f"Agent1: ✅ Schema validation passed (or max retries reached)")
                        if feedback:
                            print(f"Agent1: Schema feedback: {feedback}")
                        break
                    else:
                        # Schema needs revision - regenerate with feedback
                        print(f"Agent1: ⚠️ Schema validation failed, regenerating (retry {schema_retry_count + 1}/{max_schema_retries})...")
                        print(f"Agent1: Feedback: {feedback}")
                        schema_retry_count += 1
                        continue
                else:
                    # Schema generation failed, try next iteration or fallback
                    schema_retry_count += 1
            
            # 如果 schema 生成失败或列数不匹配，再尝试直接让 LLM 产出 CSV
            expected_cols = len(variables.get("x", [])) + 1
            if df is None or df.empty or (expected_cols > 1 and len(df.columns) < expected_cols):
                print(f"Agent1: Schema approach failed or incomplete, trying direct CSV generation...")
                df = await self.generate_data_with_llm(problem_type, user_input, variables, data_structure)
            
            # 双重兜底：仍然失败则用本地 fallback
            if df is None or df.empty or (expected_cols > 1 and len(df.columns) < expected_cols):
                print(f"Agent1: Direct CSV generation failed, using local fallback...")
                df = self.generate_synthetic_data_fallback(problem_type, user_input, variables, data_structure)

            
            csv_buffer = io.StringIO()
            df.to_csv(csv_buffer, index=False)
            dataset_csv = csv_buffer.getvalue()

            return {
                "problem": user_input,
                "variables": variables,
                "problem_type": problem_type,
                "data_structure": data_structure,
                "dataset_csv": dataset_csv,
                "dataset_preview": df.head(10).to_dict(orient="records"),
                "explanation": f"已生成 {len(df)} 行模拟数据，用于分析：{user_input}\n变量：Y={variables.get('y', 'unknown')}, X={variables.get('x', [])}"
            }
        except Exception as e:
            print(f"Agent1 Error: {traceback.format_exc()}")
            raise Exception(f"Agent1 生成失败: {str(e)}")

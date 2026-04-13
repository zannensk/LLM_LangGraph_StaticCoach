"""
Agent 2: Pipeline Parser & Preprocess Agent
解析问题并预处理数据
"""

import json
import csv
import io
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional
import httpx
import traceback


class Agent2PipelineParser:
    def __init__(self, ollama_url: str = "http://localhost:11434", model: str = "qwen2.5"):
        self.ollama_url = ollama_url
        self.model = model
        # 优化：使用连接池，复用HTTP连接
        import httpx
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

    def analyze_data_shape(self, df: pd.DataFrame) -> Dict[str, Any]:
        """分析数据形态"""
        data_shape = {
            "sampleSize": len(df),
            "hasMissing": df.isnull().any().any(),
            "hasOutliers": False,
            "distribution": "unknown"
        }
        
        # 检查数值列的分布
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) > 0:
            # 简单的正态性检查（Shapiro-Wilk test 在小样本时更可靠）
            for col in numeric_cols:
                if len(df[col].dropna()) > 3:
                    from scipy import stats
                    try:
                        _, p_value = stats.shapiro(df[col].dropna()[:5000])  # 限制样本大小
                        if p_value > 0.05:
                            data_shape["distribution"] = "normal"
                            break
                    except:
                        pass
        
        # 检查离群值（使用 IQR 方法）
        for col in numeric_cols:
            Q1 = df[col].quantile(0.25)
            Q3 = df[col].quantile(0.75)
            IQR = Q3 - Q1
            outliers = ((df[col] < (Q1 - 1.5 * IQR)) | (df[col] > (Q3 + 1.5 * IQR))).any()
            if outliers:
                data_shape["hasOutliers"] = True
                break
        
        # 检查组数（如果是分组比较）
        if "group" in df.columns:
            data_shape["groups"] = len(df["group"].unique())
        
        return data_shape

    def validate_preprocess_plan(self, df: pd.DataFrame, plan: list) -> tuple[list, list]:
        """
        对 LLM 生成的预处理计划做一次快速校验：
        - 引用的列是否存在
        - 缺失/离群/变换是否应用在数值列
        返回 (过滤后的计划, issues 列表)
        """
        issues = []
        if not plan:
            return [], issues
        
        numeric_cols = set(df.select_dtypes(include=[np.number]).columns)
        all_cols = set(df.columns)
        filtered = []
        for step in plan:
            col = step.get("column")
            action = step.get("action", "")
            method = step.get("method", "")
            
            if col and col not in all_cols:
                issues.append(f"列 {col} 不存在，已跳过该步骤。")
                continue
            if col and ("缺失" in action or "missing" in action.lower() or "离群" in action or "outlier" in action.lower() or "变换" in action or "transform" in action.lower()):
                if col not in numeric_cols:
                    issues.append(f"列 {col} 似乎不是数值列，但步骤 `{action}` 需要数值数据，已跳过。")
                    continue
            filtered.append(step)
        
        return filtered, issues
    
    async def _validate_preprocess_plan_with_agent(self, df: pd.DataFrame, plan: list, user_input: str) -> tuple:
        """
        Use LLM as Plan Validator Agent to check preprocessing plan consistency.
        Returns: (validated_plan, issues, needs_regeneration)
        """
        if not plan:
            return [], [], False
        
        # Prepare data summary for LLM
        data_summary = {
            "columns": list(df.columns),
            "dtypes": {col: str(df[col].dtype) for col in df.columns},
            "numeric_columns": list(df.select_dtypes(include=[np.number]).columns),
            "categorical_columns": list(df.select_dtypes(include=['object', 'category']).columns),
            "missing_info": {col: int(df[col].isnull().sum()) for col in df.columns if df[col].isnull().any()}
        }
        
        validation_prompt = f"""你是数据预处理计划验证专家（Plan Validator Agent）。请检查以下预处理计划的正确性和一致性。

研究问题：{user_input}
数据信息：
- 列名：{data_summary['columns']}
- 数值列：{data_summary['numeric_columns']}
- 分类列：{data_summary['categorical_columns']}
- 缺失值情况：{data_summary['missing_info']}

预处理计划：
{json.dumps(plan, ensure_ascii=False, indent=2)}

请检查：
1. 计划中引用的列是否都存在于数据中？
2. 操作是否适用于对应列的数据类型？（例如：log变换只能用于数值列，不能用于分类列）
3. 操作是否有逻辑矛盾？（例如：对没有缺失值的列填补缺失值）
4. 参数设置是否合理？

请返回 JSON 格式：
{{
  "is_valid": true/false,
  "issues": [
    {{
      "severity": "critical/warning",
      "step_index": 步骤索引,
      "issue": "问题描述",
      "suggestion": "修改建议"
    }}
  ],
  "needs_regeneration": true/false,
  "regeneration_guidance": "如果需要重新生成，给出指导意见"
}}

只返回JSON，不要其他文字。"""
        
        try:
            print(f"Agent2: Plan Validator Agent checking preprocessing plan...")
            llm_response = await self.call_ollama(validation_prompt)
            print(f"Agent2: Plan Validator response length: {len(llm_response) if llm_response else 0}")
            
            if llm_response:
                json_start = llm_response.find("{")
                json_end = llm_response.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    validation_result = json.loads(llm_response[json_start:json_end])
                    
                    is_valid = validation_result.get("is_valid", True)
                    issues_list = validation_result.get("issues", [])
                    needs_regen = validation_result.get("needs_regeneration", False)
                    
                    # Extract issue descriptions
                    issue_descriptions = []
                    critical_issues = []
                    
                    for issue in issues_list:
                        severity = issue.get("severity", "warning")
                        description = issue.get("issue", "")
                        suggestion = issue.get("suggestion", "")
                        
                        issue_text = f"[{severity.upper()}] {description}"
                        if suggestion:
                            issue_text += f" 建议: {suggestion}"
                        
                        issue_descriptions.append(issue_text)
                        
                        if severity == "critical":
                            critical_issues.append(issue)
                    
                    # Filter out problematic steps if critical issues found
                    validated_plan = plan.copy()
                    if critical_issues:
                        print(f"Agent2: Plan Validator found {len(critical_issues)} critical issues")
                        # Remove steps with critical issues
                        for issue in critical_issues:
                            step_idx = issue.get("step_index", -1)
                            if 0 <= step_idx < len(validated_plan):
                                validated_plan[step_idx] = None  # Mark for removal
                        validated_plan = [step for step in validated_plan if step is not None]
                    
                    print(f"Agent2: ✅ Plan Validator completed - Valid: {is_valid}, Issues: {len(issue_descriptions)}, Needs Regen: {needs_regen}")
                    return validated_plan, issue_descriptions, needs_regen
        
        except Exception as e:
            print(f"Agent2: Plan Validator Agent failed: {e}")
            import traceback
            traceback.print_exc()
        
        # Fallback: use simple validation
        print(f"Agent2: Plan Validator Agent failed, using simple validation")
        filtered, issues = self.validate_preprocess_plan(df, plan)
        needs_regen = len(issues) > 0
        return filtered, issues, needs_regen

    async def analyze(self, problem_def: Dict[str, Any]) -> Dict[str, Any]:
        """分析问题并预处理数据"""
        try:
            problem = problem_def.get("problem", "")
            dataset_csv = problem_def.get("dataset_csv", "")
            
            # 解析 CSV 数据
            df = pd.read_csv(io.StringIO(dataset_csv))
            
            # 分析数据形态
            data_shape = self.analyze_data_shape(df)
            
            # 识别任务类型和 Y 类型
            task_type = "compare_groups"
            y_type = "continuous"
            # 初始化解释变量
            task_type_explanation = ""
            y_type_explanation = ""
            
            # 优化：并行调用识别和解释生成
            identification_prompt = f"""你是 Stats Pipeline Agent。
给定问题和数据，请识别：
1. 任务类型：compare_groups / relationship / prediction / causal / latent
2. Y 类型：continuous / binary / multiclass / count / ordinal

问题：{problem}
数据列：{list(df.columns)}

返回 JSON：
{{
  "task_type": "...",
  "y_type": "..."
}}"""

            explanation_prompt = f"""请为以下统计任务生成简短解释（2句话，用换行分隔）：
问题：{problem}
数据列：{list(df.columns)}

请解释为什么选择这个任务类型和Y类型。第一句解释任务类型，第二句解释Y类型。"""

            try:
                print(f"Agent2: 🚀 Parallel calling LLM for identification and explanation...")
                import asyncio
                identification_response, explanation_response = await self.call_ollama_batch([
                    identification_prompt,
                    explanation_prompt
                ])
                
                # 处理识别结果
                if identification_response and not isinstance(identification_response, Exception):
                    json_start = identification_response.find("{")
                    json_end = identification_response.rfind("}") + 1
                    if json_start >= 0 and json_end > json_start:
                        json_str = identification_response[json_start:json_end]
                        parsed = json.loads(json_str)
                        task_type = parsed.get("task_type", task_type)
                        y_type = parsed.get("y_type", y_type)
                        print(f"Agent2: ✅ Parsed task_type: {task_type}, y_type: {y_type}")
                    else:
                        raise ValueError("No JSON in response")
                else:
                    raise ValueError("Empty or error response")
            except Exception as e:
                print(f"Agent2: Ollama parsing failed: {e}")
                print(f"Agent2: Using LLM fallback for task_type and y_type...")
                # 使用LLM fallback
                fallback_prompt = f"""请快速识别以下问题的任务类型和Y变量类型。

问题：{problem}
数据列：{list(df.columns)}

只返回JSON：
{{"task_type": "compare_groups/prediction/relationship/causal/latent", "y_type": "continuous/binary/multiclass/count/ordinal"}}"""
                
                try:
                    fallback_response = await self.call_ollama(fallback_prompt)
                    if fallback_response:
                        json_start = fallback_response.find("{")
                        json_end = fallback_response.rfind("}") + 1
                        if json_start >= 0 and json_end > json_start:
                            parsed = json.loads(fallback_response[json_start:json_end])
                            task_type = parsed.get("task_type", "compare_groups")
                            y_type = parsed.get("y_type", "continuous")
                            print(f"Agent2: LLM fallback - task_type: {task_type}, y_type: {y_type}")
                        else:
                            raise ValueError("No JSON in fallback response")
                    else:
                        raise ValueError("Empty fallback response")
                except Exception as fallback_error:
                    print(f"Agent2: LLM fallback also failed: {fallback_error}")
                    # 智能关键词检测兜底，优先预测/二分类/时间序列，避免误判为分组比较
                    lower_q = problem.lower()
                    
                    # 预测相关关键词（优先级最高）
                    prediction_keywords = ["预测", "forecast", "预报", "预估", "销量", "销售", "revenue", "sales"]
                    timeseries_keywords = ["时间序列", "time series", "趋势", "trend", "季节", "seasonal"]
                    classification_keywords = ["分类", "classify", "classification", "0/1", "二元", "binary", "是否", "whether"]
                    comparison_keywords = ["比较", "compare", "差异", "difference", "对比", "contrast", "组", "group"]
                    
                    # 检测关键词
                    has_prediction = any(kw in problem or kw in lower_q for kw in prediction_keywords)
                    has_timeseries = any(kw in problem or kw in lower_q for kw in timeseries_keywords)
                    has_classification = any(kw in problem or kw in lower_q for kw in classification_keywords)
                    has_comparison = any(kw in problem or kw in lower_q for kw in comparison_keywords)
                    
                    # 优先级判定：预测/时间序列 > 分类 > 比较
                    if has_prediction or has_timeseries:
                        task_type = "prediction"
                        # 进一步判断是分类还是回归
                        if has_classification:
                            y_type = "binary"
                            print(f"Agent2: Keyword detection - prediction + classification")
                        else:
                            y_type = "continuous"
                            print(f"Agent2: Keyword detection - prediction + continuous")
                    elif has_classification and not has_comparison:
                        # 纯分类问题（没有比较关键词）
                        task_type = "prediction"
                        y_type = "binary"
                        print(f"Agent2: Keyword detection - pure classification")
                    elif has_comparison:
                        # 比较差异问题
                        task_type = "compare_groups"
                        y_type = "continuous"
                        print(f"Agent2: Keyword detection - group comparison")
                    else:
                        # 最小兜底：默认为比较
                        task_type = "compare_groups"
                        y_type = "continuous"
                        print(f"Agent2: No keywords matched, using minimal fallback")
                    
                    print(f"Agent2: Keyword-based fallback - task_type: {task_type}, y_type: {y_type}")
            
            # 处理解释结果
            if explanation_response and not isinstance(explanation_response, Exception):
                parts = explanation_response.split('\n')
                if len(parts) >= 2:
                    task_type_explanation = parts[0].strip()
                    y_type_explanation = parts[1].strip()
                else:
                    task_type_explanation = explanation_response.strip()
            
            # 如果解释为空，生成默认解释
            if not task_type_explanation:
                task_type_explanation = f"根据问题描述，这是一个{task_type}类型的统计任务。"
            if not y_type_explanation:
                y_type_explanation = f"Y变量是{y_type}类型，适合使用相应的统计模型。"
            
            # 尝试使用 Ollama 识别（旧代码，已替换为上面的并行调用）
            prompt = f"""你是 Stats Pipeline Agent。
给定问题和数据，请识别：
1. 任务类型：compare_groups / relationship / prediction / causal / latent
2. Y 类型：continuous / binary / multiclass / count / ordinal

问题：{problem}
数据列：{list(df.columns)}

返回 JSON：
{{
  "task_type": "...",
  "y_type": "..."
}}"""

            try:
                print(f"Agent2: Calling Ollama to identify task_type and y_type for problem: {problem[:50]}...")
                llm_response = await self.call_ollama(prompt)
                print(f"Agent2: Ollama response received, length: {len(llm_response) if llm_response else 0}")
                if llm_response:
                    json_start = llm_response.find("{")
                    json_end = llm_response.rfind("}") + 1
                    if json_start >= 0 and json_end > json_start:
                        json_str = llm_response[json_start:json_end]
                        parsed = json.loads(json_str)
                        task_type = parsed.get("task_type", task_type)
                        y_type = parsed.get("y_type", y_type)
                        print(f"Agent2: Parsed task_type: {task_type}, y_type: {y_type}")
                    else:
                        print(f"Agent2: No JSON found in response, using fallback")
                        raise ValueError("No JSON in response")
                else:
                    print(f"Agent2: Empty response from Ollama, using fallback")
                    raise ValueError("Empty response")
            except Exception as e:
                print(f"Agent2: Ollama parsing failed: {e}")
                print(f"Agent2: Using LLM fallback for task_type and y_type...")
                # 使用LLM fallback
                fallback_prompt = f"""请快速识别以下问题的任务类型和Y变量类型。

问题：{problem}
数据列：{list(df.columns)}

只返回JSON：
{{"task_type": "compare_groups/prediction/relationship/causal/latent", "y_type": "continuous/binary/multiclass/count/ordinal"}}"""
                
                try:
                    fallback_response = await self.call_ollama(fallback_prompt)
                    if fallback_response:
                        json_start = fallback_response.find("{")
                        json_end = fallback_response.rfind("}") + 1
                        if json_start >= 0 and json_end > json_start:
                            parsed = json.loads(fallback_response[json_start:json_end])
                            task_type = parsed.get("task_type", "compare_groups")
                            y_type = parsed.get("y_type", "continuous")
                            print(f"Agent2: LLM fallback - task_type: {task_type}, y_type: {y_type}")
                        else:
                            raise ValueError("No JSON in fallback response")
                    else:
                        raise ValueError("Empty fallback response")
                except Exception as fallback_error:
                    print(f"Agent2: LLM fallback also failed: {fallback_error}")
                    # 最简单的fallback
                    task_type = "compare_groups"
                    y_type = "continuous"
                    print(f"Agent2: Using minimal fallback - task_type: {task_type}, y_type: {y_type}")
            
            # 数据预处理 - 使用LLM决定如何处理数据
            preprocess_steps = []
            plan_issues = []
            clean_df = df.copy()
            
            # 使用LLM决定预处理策略
            preprocessing_prompt = f"""你是数据预处理专家。请分析以下数据并决定如何处理。

问题：{problem}
任务类型：{task_type}
Y变量类型：{y_type}
数据形态：
- 分布：{data_shape.get('distribution', '未知')}
- 是否有缺失值：{data_shape.get('hasMissing', False)}
- 是否有离群值：{data_shape.get('hasOutliers', False)}
- 样本量：{data_shape.get('sampleSize', len(df))}
- 数据列：{list(df.columns)}
- 数值列统计：{df.describe().to_dict() if len(df.select_dtypes(include=[np.number]).columns) > 0 else '无数值列'}

请返回 JSON 格式的预处理计划：
{{
  "preprocess_plan": [
    {{
      "action": "处理缺失值/处理离群值/数据变换/无需处理",
      "column": "列名（如果有）",
      "method": "具体方法（如：中位数填补/Winsorization/log变换/标准化）",
      "reason": "为什么选择这个方法（2-3句话）",
      "parameters": {{"key": "value"}}
    }}
  ],
  "explanation": "整体预处理策略的解释（2-3句话）"
}}

只返回JSON，不要其他文字。"""
            
            try:
                print(f"Agent2: Calling LLM to decide preprocessing strategy...")
                
                # Retry loop for plan generation with validation
                max_retries = 2
                retry_count = 0
                preprocess_plan = []
                overall_explanation = ""
                plan_issues = []
                
                while retry_count < max_retries:
                    # Generate preprocessing plan
                    retry_guidance = ""
                    if retry_count > 0:
                        retry_guidance = f"\n\n[RETRY {retry_count}] 上一次生成的计划存在以下问题，请修正：\n" + "\n".join(plan_issues)
                    
                    preprocessing_prompt_with_guidance = preprocessing_prompt + retry_guidance
                    llm_response = await self.call_ollama(preprocessing_prompt_with_guidance)
                    print(f"Agent2: LLM preprocessing response length: {len(llm_response) if llm_response else 0}")
                    
                    if llm_response:
                        json_start = llm_response.find("{")
                        json_end = llm_response.rfind("}") + 1
                        if json_start >= 0 and json_end > json_start:
                            json_str = llm_response[json_start:json_end]
                            parsed = json.loads(json_str)
                            preprocess_plan = parsed.get("preprocess_plan", [])
                            overall_explanation = parsed.get("explanation", "")
                            
                            # Validate plan with Plan Validator Agent
                            validated_plan, validation_issues, needs_regen = await self._validate_preprocess_plan_with_agent(
                                df, preprocess_plan, problem
                            )
                            
                            if not needs_regen or retry_count >= max_retries - 1:
                                # Plan is valid or we've exhausted retries
                                preprocess_plan = validated_plan
                                plan_issues = validation_issues
                                print(f"Agent2: ✅ Plan validation passed (or max retries reached)")
                                break
                            else:
                                # Plan needs regeneration
                                print(f"Agent2: ⚠️ Plan validation failed, regenerating (retry {retry_count + 1}/{max_retries})...")
                                plan_issues = validation_issues
                                retry_count += 1
                                continue
                        else:
                            raise ValueError("No JSON in LLM response")
                    else:
                        raise ValueError("Empty LLM response")
                
                # Execute validated preprocessing plan
                print(f"Agent2: ✅ LLM generated preprocessing plan with {len(preprocess_plan)} steps")
                
                # 执行LLM建议的预处理步骤
                for step_plan in preprocess_plan:
                    action = step_plan.get("action", "")
                    column = step_plan.get("column", "")
                    method = step_plan.get("method", "")
                    reason = step_plan.get("reason", "")
                    params = step_plan.get("parameters", {})
                    
                    if "缺失值" in action or "missing" in action.lower():
                        if column and column in clean_df.columns:
                            if "中位数" in method or "median" in method.lower():
                                clean_df[column].fillna(clean_df[column].median(), inplace=True)
                            elif "均值" in method or "mean" in method.lower():
                                clean_df[column].fillna(clean_df[column].mean(), inplace=True)
                            elif "众数" in method or "mode" in method.lower():
                                clean_df[column].fillna(clean_df[column].mode()[0] if len(clean_df[column].mode()) > 0 else 0, inplace=True)
                            else:
                                # 默认中位数
                                clean_df[column].fillna(clean_df[column].median(), inplace=True)
                            preprocess_steps.append({
                                "action": f"{method}填补 {column} 的缺失值",
                                "explanation": reason
                            })
                    
                    elif "离群值" in action or "outlier" in action.lower():
                        if column and column in clean_df.columns:
                            if "Winsorization" in method or "winsor" in method.lower():
                                percentile_lower = params.get("lower", 1)
                                percentile_upper = params.get("upper", 99)
                                Q1 = clean_df[column].quantile(percentile_lower / 100)
                                Q99 = clean_df[column].quantile(percentile_upper / 100)
                                clean_df[column] = clean_df[column].clip(lower=Q1, upper=Q99)
                                preprocess_steps.append({
                                    "action": f"对 {column} 进行 Winsorization ({percentile_lower}%-{percentile_upper}%)",
                                    "explanation": reason
                                })
                            elif "删除" in method or "remove" in method.lower():
                                Q1 = clean_df[column].quantile(0.01)
                                Q99 = clean_df[column].quantile(0.99)
                                clean_df = clean_df[(clean_df[column] >= Q1) & (clean_df[column] <= Q99)]
                                preprocess_steps.append({
                                    "action": f"删除 {column} 的离群值",
                                    "explanation": reason
                                })
                    
                    elif "变换" in action or "transform" in action.lower():
                        if column and column in clean_df.columns:
                            if "log" in method.lower():
                                clean_df[column] = np.log1p(clean_df[column] - clean_df[column].min() + 1)
                                preprocess_steps.append({
                                    "action": f"对 {column} 进行 log 变换",
                                    "explanation": reason
                                })
                            elif "标准化" in method or "standardize" in method.lower():
                                clean_df[column] = (clean_df[column] - clean_df[column].mean()) / clean_df[column].std()
                                preprocess_steps.append({
                                    "action": f"对 {column} 进行标准化",
                                    "explanation": reason
                                })
                    
                    elif "无需处理" in action or "no preprocessing" in action.lower():
                        preprocess_steps.append({
                            "action": "无需预处理",
                            "explanation": reason or "数据质量良好，无需进行额外的预处理步骤。"
                        })
                
                if overall_explanation:
                    # 将整体解释添加到第一个步骤或作为单独的解释
                    if preprocess_steps:
                        preprocess_steps[0]["overall_explanation"] = overall_explanation
            except Exception as e:
                print(f"Agent2: LLM preprocessing failed: {e}, using fallback")
                # Fallback到原来的逻辑
                if data_shape.get("hasMissing"):
                    numeric_cols = clean_df.select_dtypes(include=[np.number]).columns
                    for col in numeric_cols:
                        if clean_df[col].isnull().any():
                            missing_count = clean_df[col].isnull().sum()
                            missing_ratio = missing_count / len(clean_df) * 100
                            clean_df[col].fillna(clean_df[col].median(), inplace=True)
                            preprocess_steps.append({
                                "action": f"用中位数填补 {col} 的缺失值",
                                "explanation": f"检测到 {col} 有 {missing_count} 个缺失值 ({missing_ratio:.2f}%)。由于中位数对异常值不敏感，且能保持数据分布的中心趋势，因此选择中位数填补。"
                            })
                
                if data_shape.get("hasOutliers"):
                    numeric_cols = clean_df.select_dtypes(include=[np.number]).columns
                    for col in numeric_cols:
                        Q1 = clean_df[col].quantile(0.01)
                        Q99 = clean_df[col].quantile(0.99)
                        outliers_lower = (clean_df[col] < Q1).sum()
                        outliers_upper = (clean_df[col] > Q99).sum()
                        total_outliers = outliers_lower + outliers_upper
                        outlier_ratio = total_outliers / len(clean_df) * 100
                        clean_df[col] = clean_df[col].clip(lower=Q1, upper=Q99)
                        preprocess_steps.append({
                            "action": f"对 {col} 进行 Winsorization (1%-99%)",
                            "explanation": f"检测到 {col} 有 {total_outliers} 个离群值 ({outlier_ratio:.2f}%)。Winsorization 通过将极端值替换为指定分位数的值来减少其影响，适用于保留大部分数据信息同时降低异常值对模型影响的场景。"
                        })
                
                if not preprocess_steps:
                    preprocess_steps.append({
                        "action": "无需预处理",
                        "explanation": "数据质量良好，无需进行额外的预处理步骤。"
                    })
            
            # 转换为 CSV
            csv_buffer = io.StringIO()
            clean_df.to_csv(csv_buffer, index=False)
            clean_dataset_csv = csv_buffer.getvalue()
            
            # 从 preprocess_steps 中提取 explanations（如果需要单独返回）
            preprocess_explanations = [step.get("explanation", "") for step in preprocess_steps]
            
            return {
                "task_type": task_type,
                "y_type": y_type,
                "task_type_explanation": task_type_explanation,
                "y_type_explanation": y_type_explanation,
                "data_shape": data_shape,
                "preprocess_steps": preprocess_steps,
                "preprocess_explanations": preprocess_explanations,
                "preprocess_issues": plan_issues,
                "clean_dataset_csv": clean_dataset_csv,
                "problem": problem
            }
        except Exception as e:
            print(f"Agent2 Error: {traceback.format_exc()}")
            raise Exception(f"Agent2 分析失败: {str(e)}")


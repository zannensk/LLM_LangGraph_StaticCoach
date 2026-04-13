"""
Agent 3: Modeling & Interpretation Agent
模型训练、可视化和业务解释
"""

import json
import csv
import io
import base64
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, Any, Optional
import httpx
import traceback

# 设置中文字体和暗色主题
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
# 强制使用暗色主题
plt.rcParams['figure.facecolor'] = '#0f172a'
plt.rcParams['axes.facecolor'] = '#1e293b'
plt.rcParams['axes.edgecolor'] = 'white'
plt.rcParams['axes.labelcolor'] = 'white'
plt.rcParams['xtick.color'] = 'white'
plt.rcParams['ytick.color'] = 'white'
plt.rcParams['text.color'] = 'white'
plt.rcParams['grid.color'] = 'white'
plt.rcParams['grid.alpha'] = 0.3


class Agent3Modeling:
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

    async def select_model_with_llm(self, task_type: str, y_type: str, data_shape: Dict[str, Any], problem: str) -> str:
        """使用LLM选择模型"""
        prompt = f"""你是统计建模专家。请根据以下信息选择最合适的统计模型。

问题：{problem}
任务类型：{task_type}
Y变量类型：{y_type}
数据形态：
- 分布：{data_shape.get('distribution', '未知')}
- 组数：{data_shape.get('groups', '未知')}
- 样本量：{data_shape.get('sampleSize', '未知')}
- 是否有缺失值：{data_shape.get('hasMissing', False)}
- 是否有离群值：{data_shape.get('hasOutliers', False)}

请返回 JSON 格式：
{{
  "model": "模型名称（如：独立样本 t-test, Mann-Whitney U test, ANOVA, Kruskal-Wallis, Linear Regression, Logistic Regression）",
  "reason": "为什么选择这个模型（2-3句话）"
}}

只返回JSON，不要其他文字。"""
        
        try:
            print(f"Agent3: Calling LLM to select model...")
            llm_response = await self.call_ollama(prompt)
            print(f"Agent3: LLM model selection response length: {len(llm_response) if llm_response else 0}")
            
            if llm_response:
                json_start = llm_response.find("{")
                json_end = llm_response.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = llm_response[json_start:json_end]
                    parsed = json.loads(json_str)
                    model_name = parsed.get("model", "")
                    reason = parsed.get("reason", "")
                    
                    if model_name:
                        print(f"Agent3: ✅ LLM selected model: {model_name}")
                        print(f"Agent3: Reason: {reason}")
                        return model_name
        except Exception as e:
            print(f"Agent3: LLM model selection failed: {e}, using LLM fallback")
        
        # 使用LLM fallback
        return await self.select_model_fallback(task_type, y_type, data_shape, problem)
    
    async def select_model_fallback(self, task_type: str, y_type: str, data_shape: Dict[str, Any], problem: str) -> str:
        """使用LLM选择模型（fallback，更通用）"""
        prompt = f"""你是统计建模专家。请根据以下信息快速选择最合适的统计模型。

问题：{problem}
任务类型：{task_type}
Y变量类型：{y_type}
数据形态：{data_shape}

只返回JSON：
{{"model": "模型名称"}}"""
        
        try:
            llm_response = await self.call_ollama(prompt)
            if llm_response:
                json_start = llm_response.find("{")
                json_end = llm_response.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    parsed = json.loads(llm_response[json_start:json_end])
                    model_name = parsed.get("model", "")
                    if model_name:
                        return model_name
        except:
            pass
        
        # 智能关键词检测fallback
        lower_problem = problem.lower()
        
        # 预测任务
        if task_type == "prediction":
            # 分类预测
            if y_type == "binary" or "分类" in problem or "classification" in lower_problem:
                print(f"Agent3: Keyword fallback - Logistic Regression for binary classification")
                return "Logistic Regression"
            # 回归预测
            elif y_type == "continuous" or "预测" in problem or "forecast" in lower_problem:
                print(f"Agent3: Keyword fallback - Linear Regression for continuous prediction")
                return "Linear Regression"
        
        # 比较任务
        elif task_type == "compare_groups":
            n_groups = data_shape.get("groups", 2)
            # 多组比较
            if n_groups > 2 or "多组" in problem or "multiple groups" in lower_problem:
                # 检查是否需要非参数检验
                if "非参数" in problem or "non-parametric" in lower_problem or data_shape.get("distribution") == "non-normal":
                    print(f"Agent3: Keyword fallback - Kruskal-Wallis for multiple groups (non-parametric)")
                    return "Kruskal-Wallis"
                else:
                    print(f"Agent3: Keyword fallback - ANOVA for multiple groups")
                    return "ANOVA"
            # 两组比较
            else:
                # 检查是否需要非参数检验
                if "非参数" in problem or "non-parametric" in lower_problem or data_shape.get("distribution") == "non-normal":
                    print(f"Agent3: Keyword fallback - Mann-Whitney U test (non-parametric)")
                    return "Mann-Whitney U test"
                else:
                    print(f"Agent3: Keyword fallback - t-test for two groups")
                    return "独立样本 t-test"
        
        # 最简单的hardcoded fallback
        print(f"Agent3: Using hardcoded fallback based on task_type and y_type")
        if task_type == "prediction" and y_type == "binary":
            return "Logistic Regression"
        elif task_type == "prediction" and y_type == "continuous":
            return "Linear Regression"
        elif task_type == "compare_groups":
            return "独立样本 t-test"
        else:
            return "Linear Regression"


    def train_model(self, df: pd.DataFrame, model_name: str, task_type: str, y_col: str) -> Dict[str, Any]:
        """训练模型并返回指标"""
        if model_name == "独立样本 t-test" or model_name == "t-test":
            if "group" in df.columns:
                groups = df["group"].unique()
                if len(groups) == 2:
                    group1_data = df[df["group"] == groups[0]][y_col].dropna()
                    group2_data = df[df["group"] == groups[1]][y_col].dropna()
                    
                    t_stat, p_value = stats.ttest_ind(group1_data, group2_data)
                    # 确保转换为 Python 原生类型
                    t_stat = float(t_stat)
                    p_value = float(p_value)
                    
                    mean1 = float(group1_data.mean())
                    mean2 = float(group2_data.mean())
                    diff = float(mean1 - mean2)
                    
                    # 计算置信区间
                    se = float(np.sqrt(group1_data.var()/len(group1_data) + group2_data.var()/len(group2_data)))
                    ci_lower = float(diff - 1.96 * se)
                    ci_upper = float(diff + 1.96 * se)
                    
                    # 确保 significant 是 Python bool
                    p_value_py = float(p_value)
                    comparison_result = p_value_py < 0.05
                    if isinstance(comparison_result, np.bool_) or type(comparison_result).__name__ == 'bool_':
                        is_significant = bool(comparison_result.item() if hasattr(comparison_result, 'item') else comparison_result)
                    else:
                        is_significant = bool(comparison_result)
                    is_significant = True if is_significant else False
                    
                    metrics = {
                        "model": "独立样本 t-test",
                        "group1_mean": round(mean1, 2),
                        "group2_mean": round(mean2, 2),
                        "mean_difference": round(diff, 2),
                        "t_statistic": round(t_stat, 3),
                        "p_value": round(p_value, 4),
                        "ci_95_lower": round(ci_lower, 2),
                        "ci_95_upper": round(ci_upper, 2),
                        "significant": is_significant
                    }
                    
                    # 最终验证：确保所有值都是 Python 原生类型
                    for key, value in list(metrics.items()):
                        if isinstance(value, (np.integer, np.int_, np.intc, np.intp)):
                            metrics[key] = int(value)
                        elif isinstance(value, (np.floating, np.float_, np.float16, np.float32, np.float64)):
                            metrics[key] = float(value)
                        elif isinstance(value, np.bool_) or type(value).__name__ == 'bool_':
                            bool_val = bool(value.item() if hasattr(value, 'item') else value)
                            metrics[key] = True if bool_val else False
                    
                    return metrics
        
        elif model_name == "Mann-Whitney U test":
            # Mann-Whitney U test (非参数检验)
            if "group" in df.columns:
                groups = df["group"].unique()
                if len(groups) == 2:
                    group1_data = df[df["group"] == groups[0]][y_col].dropna()
                    group2_data = df[df["group"] == groups[1]][y_col].dropna()
                    
                    u_stat, p_value = stats.mannwhitneyu(group1_data, group2_data, alternative='two-sided')
                    u_stat = float(u_stat)
                    p_value = float(p_value)
                    
                    mean1 = float(group1_data.median())  # 非参数检验用中位数
                    mean2 = float(group2_data.median())
                    diff = float(mean1 - mean2)
                    
                    # 计算中位数的置信区间（使用 Bootstrap 方法简化）
                    from scipy.stats import bootstrap
                    try:
                        def median_diff(data):
                            return np.median(data[:len(group1_data)]) - np.median(data[len(group1_data):])
                        bootstrap_result = bootstrap(
                            (np.concatenate([group1_data, group2_data]),),
                            median_diff,
                            n_resamples=1000,
                            confidence_level=0.95
                        )
                        ci_lower = float(bootstrap_result.confidence_interval.low)
                        ci_upper = float(bootstrap_result.confidence_interval.high)
                    except:
                        # 如果 Bootstrap 失败，使用简单估计
                        se = float(np.sqrt(group1_data.var()/len(group1_data) + group2_data.var()/len(group2_data)))
                        ci_lower = float(diff - 1.96 * se)
                        ci_upper = float(diff + 1.96 * se)
                    
                    is_significant = bool(p_value < 0.05)
                    
                    metrics = {
                        "model": "Mann-Whitney U test",
                        "group1_median": round(mean1, 2),
                        "group2_median": round(mean2, 2),
                        "median_difference": round(diff, 2),
                        "u_statistic": round(u_stat, 3),
                        "p_value": round(p_value, 4),
                        "ci_95_lower": round(ci_lower, 2),
                        "ci_95_upper": round(ci_upper, 2),
                        "significant": is_significant
                    }
                    
                    # 确保所有值都是 Python 原生类型
                    for key, value in list(metrics.items()):
                        if isinstance(value, (np.integer, np.int_, np.intc, np.intp)):
                            metrics[key] = int(value)
                        elif isinstance(value, (np.floating, np.float_, np.float16, np.float32, np.float64)):
                            metrics[key] = float(value)
                        elif isinstance(value, np.bool_) or type(value).__name__ == 'bool_':
                            bool_val = bool(value.item() if hasattr(value, 'item') else value)
                            metrics[key] = True if bool_val else False
                    
                    return metrics
        
        elif model_name == "Logistic Regression":
            try:
                from sklearn.linear_model import LogisticRegression
                from sklearn.metrics import roc_auc_score, accuracy_score
            except ImportError:
                return {"model": "Logistic Regression", "error": "sklearn not available"}
            
            feature_cols = [col for col in df.columns if col != y_col and df[col].dtype in [np.number]]
            if not feature_cols:
                feature_cols = [col for col in df.columns if col != y_col]
                for col in feature_cols:
                    if df[col].dtype == 'object':
                        df[col] = pd.Categorical(df[col]).codes
            
            X = df[feature_cols].fillna(0)
            y = df[y_col]
            
            if len(y.unique()) == 2:
                model = LogisticRegression(max_iter=1000)
                model.fit(X, y)
                y_pred = model.predict(X)
                y_proba = model.predict_proba(X)[:, 1]
                
                metrics = {
                    "model": "Logistic Regression",
                    "accuracy": float(round(accuracy_score(y, y_pred), 3)),
                    "auc": float(round(roc_auc_score(y, y_proba), 3)) if len(y.unique()) == 2 else None,
                    "coefficients": {col: float(round(coef, 3)) for col, coef in zip(feature_cols, model.coef_[0])},
                    "intercept": float(round(model.intercept_[0], 3))
                }
                return metrics
        
        elif model_name == "Linear Regression":
            try:
                from sklearn.linear_model import LinearRegression
                from sklearn.metrics import r2_score
            except ImportError:
                return {"model": "Linear Regression", "error": "sklearn not available"}
            
            feature_cols = [col for col in df.columns if col != y_col and df[col].dtype in [np.number]]
            if not feature_cols:
                feature_cols = [col for col in df.columns if col != y_col]
                for col in feature_cols:
                    if df[col].dtype == 'object':
                        df[col] = pd.Categorical(df[col]).codes
            
            X = df[feature_cols].fillna(0)
            y = df[y_col]
            
            model = LinearRegression()
            model.fit(X, y)
            y_pred = model.predict(X)
            
            metrics = {
                "model": "Linear Regression",
                "r2_score": float(round(r2_score(y, y_pred), 3)),
                "coefficients": {col: float(round(coef, 3)) for col, coef in zip(feature_cols, model.coef_)},
                "intercept": float(round(model.intercept_, 3))
            }
            return metrics
        
        elif model_name == "ANOVA":
            # 单因素ANOVA
            if "group" in df.columns:
                groups = df["group"].unique()
                if len(groups) > 2:
                    group_data = [df[df["group"] == g][y_col].dropna() for g in groups]
                    f_stat, p_value = stats.f_oneway(*group_data)
                    f_stat = float(f_stat)
                    p_value = float(p_value)
                    
                    means = [float(data.mean()) for data in group_data]
                    stds = [float(data.std()) for data in group_data]
                    
                    is_significant = bool(p_value < 0.05)
                    
                    metrics = {
                        "model": "ANOVA",
                        "groups": [str(g) for g in groups],
                        "group_means": [round(m, 2) for m in means],
                        "group_stds": [round(s, 2) for s in stds],
                        "f_statistic": round(f_stat, 3),
                        "p_value": round(p_value, 4),
                        "significant": is_significant
                    }
                    return metrics
        
        elif model_name == "Kruskal-Wallis":
            # Kruskal-Wallis检验（非参数多组比较）
            if "group" in df.columns:
                groups = df["group"].unique()
                if len(groups) > 2:
                    group_data = [df[df["group"] == g][y_col].dropna() for g in groups]
                    h_stat, p_value = stats.kruskal(*group_data)
                    h_stat = float(h_stat)
                    p_value = float(p_value)
                    
                    medians = [float(np.median(data)) for data in group_data]
                    
                    is_significant = bool(p_value < 0.05)
                    
                    metrics = {
                        "model": "Kruskal-Wallis",
                        "groups": [str(g) for g in groups],
                        "group_medians": [round(m, 2) for m in medians],
                        "h_statistic": round(h_stat, 3),
                        "p_value": round(p_value, 4),
                        "significant": is_significant
                    }
                    return metrics
        
        return {"model": model_name, "error": "Model not implemented"}

    async def generate_visualization_with_llm(self, df: pd.DataFrame, model_name: str, task_type: str, y_col: str, metrics: Dict[str, Any], problem: str) -> str:
        """使用LLM智能选择并生成可视化代码"""
        import json as json_module
        
        # 准备详细的数据摘要
        data_summary = {
            "columns": list(df.columns),
            "shape": list(df.shape),
            "dtypes": {col: str(df[col].dtype) for col in df.columns},
            "numeric_columns": list(df.select_dtypes(include=[np.number]).columns),
            "categorical_columns": list(df.select_dtypes(include=['object', 'category']).columns)
        }
        
        # Y变量统计
        if y_col in df.columns:
            y_data = df[y_col].dropna()
            data_summary["y_stats"] = {
                "mean": float(y_data.mean()),
                "std": float(y_data.std()),
                "min": float(y_data.min()),
                "max": float(y_data.max()),
                "median": float(y_data.median()),
                "n_unique": int(y_data.nunique()),
                "is_binary": bool(y_data.nunique() == 2)
            }
        
        # 查找分组变量和特征变量
        group_col = None
        feature_cols = []
        
        if "group" in df.columns:
            group_col = "group"
        else:
            categorical_cols = df.select_dtypes(include=['object', 'category']).columns
            if len(categorical_cols) > 0:
                group_col = categorical_cols[0]
        
        # 特征变量（X变量）
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        feature_cols = [col for col in numeric_cols if col != y_col]
        
        if group_col:
            groups = df[group_col].unique()
            data_summary["groups"] = [str(g) for g in groups]
            data_summary["group_col"] = group_col
            data_summary["n_groups"] = len(groups)
        
        if feature_cols:
            data_summary["feature_columns"] = feature_cols[:5]  # 限制前5个特征
        
        # 第一步：让LLM选择最合适的图表类型
        chart_selection_prompt = f"""你是数据可视化专家。请根据以下信息选择最合适的可视化图表类型。

研究问题：{problem}
统计模型：{model_name}
任务类型：{task_type}
Y变量：{y_col}
数据特征：{json_module.dumps(data_summary, ensure_ascii=False, default=str)}
模型结果：{json_module.dumps(metrics, ensure_ascii=False, default=str)}

请返回 JSON 格式：
{{
  "chart_type": "图表类型（如：boxplot, scatter, bar, histogram, heatmap, roc_curve, confusion_matrix等）",
  "chart_config": {{
    "subplots": true/false,
    "n_subplots": 数字,
    "subplot_types": ["图表类型1", "图表类型2"],
    "layout": "1x2/2x1/2x2等"
  }},
  "reason": "为什么选择这种图表类型（1-2句话）",
  "key_insights": ["要展示的关键洞察1", "要展示的关键洞察2"]
}}

只返回JSON，不要其他文字。"""
        
        try:
            print(f"Agent3: Step 1 - Calling LLM to select chart type...")
            chart_selection_response = await self.call_ollama(chart_selection_prompt)
            print(f"Agent3: Chart selection response length: {len(chart_selection_response) if chart_selection_response else 0}")
            
            chart_config = None
            if chart_selection_response:
                json_start = chart_selection_response.find("{")
                json_end = chart_selection_response.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    try:
                        chart_config = json.loads(chart_selection_response[json_start:json_end])
                        print(f"Agent3: ✅ Selected chart type: {chart_config.get('chart_type', 'unknown')}")
                        print(f"Agent3: Reason: {chart_config.get('reason', 'N/A')}")
                    except Exception as e:
                        print(f"Agent3: ⚠️ Failed to parse chart selection JSON: {e}")
                        print(f"Agent3: Chart selection raw preview: {chart_selection_response[:200]}")
                        chart_config = None
            
            # 第二步：基于选择的图表类型生成代码
            code_generation_prompt = f"""你是Python数据可视化编程专家。请根据以下信息生成matplotlib可视化代码。

研究问题：{problem}
统计模型：{model_name}
任务类型：{task_type}
Y变量：{y_col}
数据摘要：{json_module.dumps(data_summary, ensure_ascii=False, default=str)}
模型结果：{json_module.dumps(metrics, ensure_ascii=False, default=str)}
选择的图表类型：{json_module.dumps(chart_config, ensure_ascii=False) if chart_config else '未指定，请根据模型类型智能选择'}

要求：
1. 根据选择的图表类型生成相应的matplotlib代码
2. 使用暗色主题：
   - 背景色：#0f172a
   - 坐标轴背景：#1e293b
   - 文字颜色：白色
   - 网格：白色，透明度0.3
3. 代码必须使用以下变量：
   - df: 数据框（pandas DataFrame）
   - y_col: Y变量名（字符串）
   - metrics: 模型结果字典
   - group_col: 分组变量名（如果有，可能是None）
   - feature_cols: 特征变量列表（如果有）
4. 代码必须创建图形并保存，使用：
   ```python
   fig, ax = plt.subplots(...)  # 或 fig, axes = plt.subplots(...)
   # ... 绘图代码 ...
   plt.tight_layout()
   ```
5. 不要调用plt.savefig，图形会在代码执行后保存
6. 确保代码完整、可运行，包含所有必要的import语句

只返回Python代码，不要其他解释。代码应该包含在```python和```之间。"""
            
            print(f"Agent3: Step 2 - Calling LLM to generate visualization code...")
            llm_response = await self.call_ollama(code_generation_prompt)
            print(f"Agent3: Code generation response length: {len(llm_response) if llm_response else 0}")
            
            if llm_response:
                # 提取Python代码块
                code_start = llm_response.find("```python")
                if code_start == -1:
                    code_start = llm_response.find("```")
                if code_start >= 0:
                    code_end = llm_response.find("```", code_start + 3)
                    if code_end > code_start:
                        code = llm_response[code_start + (10 if "```python" in llm_response[code_start:code_start+10] else 3):code_end].strip()
                    else:
                        code = llm_response[code_start + 10:].strip()
                else:
                    code = llm_response.strip()
                
                # Validate code with Viz Safety Agent before execution
                is_safe, safety_feedback = await self._validate_viz_code_with_agent(code, df, y_col)
                
                if not is_safe:
                    print(f"Agent3: ⚠️ Viz Safety Agent flagged code as unsafe")
                    print(f"Agent3: Safety feedback: {safety_feedback}")
                    print(f"Agent3: Skipping code execution, using fallback visualization")
                    raise ValueError(f"Unsafe visualization code: {safety_feedback}")
                
                print(f"Agent3: ✅ Viz Safety Agent approved code")
                if safety_feedback:
                    print(f"Agent3: Safety feedback: {safety_feedback}")
                
                # 执行代码生成可视化
                try:
                    # 重置matplotlib状态
                    plt.close('all')
                    plt.style.use('dark_background')
                    plt.rcParams.update({
                        'figure.facecolor': '#0f172a',
                        'axes.facecolor': '#1e293b',
                        'axes.edgecolor': 'white',
                        'axes.labelcolor': 'white',
                        'xtick.color': 'white',
                        'ytick.color': 'white',
                        'text.color': 'white',
                        'grid.color': 'white',
                        'grid.alpha': 0.3
                    })
                    
                    # 创建安全的执行环境
                    exec_globals = {
                        'df': df,
                        'y_col': y_col,
                        'metrics': metrics,
                        'plt': plt,
                        'np': np,
                        'pd': pd,
                        'sns': sns,
                        'stats': stats,
                        'group_col': group_col,
                        'feature_cols': feature_cols
                    }
                    
                    # 执行代码
                    exec(code, exec_globals)
                    
                    # 确保图形已创建
                    if 'fig' not in exec_globals:

                        # 尝试从plt获取当前图形
                        fig = plt.gcf()
                    else:
                        fig = exec_globals['fig']
                    
                    # 确保使用暗色主题
                    fig.patch.set_facecolor('#0f172a')
                    if hasattr(fig, 'axes'):
                        for ax in fig.axes:
                            if hasattr(ax, 'set_facecolor'):
                                ax.set_facecolor('#1e293b')
                    
                    plt.tight_layout()
                    
                    # 保存图像到base64
                    buffer = io.BytesIO()
                    plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight',
                               facecolor='#0f172a', edgecolor='none', transparent=False)
                    buffer.seek(0)
                    img_base64 = base64.b64encode(buffer.read()).decode('utf-8')
                    buffer.close()
                    plt.close('all')
                    
                    print(f"Agent3: ✅ Generated visualization using optimized single LLM call")
                    return img_base64
                except Exception as e:
                    print(f"Agent3: Failed to execute LLM visualization code: {e}")
                    print(f"Agent3: Code preview (first 500 chars): {code[:500]}")
                    import traceback
                    traceback.print_exc()
        except Exception as e:
            print(f"Agent3: LLM visualization generation failed: {e}")
            import traceback
            traceback.print_exc()
        
        # Fallback到原来的可视化方法
        print(f"Agent3: Using fallback visualization method")
        return self.generate_visualization(df, model_name, task_type, y_col, metrics)
    
    def generate_visualization(self, df: pd.DataFrame, model_name: str, task_type: str, y_col: str, metrics: Dict[str, Any]) -> str:
        """生成可视化图表（返回 base64）"""
        try:
            # 重置matplotlib状态，确保使用暗色主题
            plt.close('all')
            # 设置暗色主题样式
            plt.style.use('dark_background')
            # 强制设置全局参数
            plt.rcParams.update({
                'figure.facecolor': '#0f172a',
                'axes.facecolor': '#1e293b',
                'axes.edgecolor': 'white',
                'axes.labelcolor': 'white',
                'xtick.color': 'white',
                'ytick.color': 'white',
                'text.color': 'white',
                'grid.color': 'white',
                'grid.alpha': 0.3
            })
            
            # 初始化 fig 变量，确保所有分支都能使用
            fig = None
            
            # 处理所有比较差异的模型（t-test, Mann-Whitney, ANOVA等）
            # 检查是否有分组变量（可能是"group"列，也可能是多个因子列）
            group_col = None
            if "group" in df.columns:
                group_col = "group"
            else:
                # 查找分类变量列（可能是因子列）
                categorical_cols = df.select_dtypes(include=['object', 'category']).columns
                if len(categorical_cols) > 0:
                    group_col = categorical_cols[0]  # 使用第一个分类变量
            
            if ("t-test" in model_name or "Mann-Whitney" in model_name or "ANOVA" in model_name or "Kruskal" in model_name) and group_col:
                groups = df[group_col].unique()
                data_to_plot = [df[df[group_col] == g][y_col].dropna() for g in groups]
                
                # 创建子图
                fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 6))
                fig.patch.set_facecolor('#0f172a')  # slate-950 背景色
                ax1.set_facecolor('#1e293b')  # slate-800 背景色
                ax2.set_facecolor('#1e293b')
                
                # 子图1: 箱线图
                bp = ax1.boxplot(data_to_plot, labels=groups, patch_artist=True)
                for i, patch in enumerate(bp['boxes']):
                    patch.set_facecolor(['#10b981', '#3b82f6'][i % 2])  # emerald-500, blue-500
                    patch.set_alpha(0.8)
                    patch.set_edgecolor('white')
                    patch.set_linewidth(1.5)
                ax1.set_ylabel(y_col, color='white', fontsize=11, fontweight='bold')
                ax1.set_title("组别比较 (Box Plot)", fontsize=13, color='white', pad=15, fontweight='bold')
                ax1.tick_params(colors='white', labelsize=10)
                ax1.grid(True, alpha=0.3, color='white', linestyle='--')
                
                # 子图2: 均值与置信区间
                means = [float(df[df[group_col] == g][y_col].mean()) for g in groups]
                ci_lower = [float(df[df[group_col] == g][y_col].mean() - 1.96 * df[df[group_col] == g][y_col].std() / np.sqrt(len(df[df[group_col] == g]))) for g in groups]
                ci_upper = [float(df[df[group_col] == g][y_col].mean() + 1.96 * df[df[group_col] == g][y_col].std() / np.sqrt(len(df[df[group_col] == g]))) for g in groups]
                
                x_pos = np.arange(len(groups))
                colors = ['#10b981', '#3b82f6', '#8b5cf6', '#f59e0b']
                bars = ax2.bar(x_pos, means, yerr=[np.array(means) - np.array(ci_lower), np.array(ci_upper) - np.array(means)], 
                              capsize=8, color=[colors[i % len(colors)] for i in range(len(groups))], 
                              alpha=0.9, edgecolor='white', linewidth=2)
                ax2.set_xticks(x_pos)
                ax2.set_xticklabels(groups, color='white', fontsize=11, fontweight='bold')
                ax2.set_ylabel(y_col, color='white', fontsize=11, fontweight='bold')
                ax2.set_title("均值与95%置信区间", fontsize=13, color='white', pad=15, fontweight='bold')
                ax2.tick_params(colors='white', labelsize=10)
                ax2.grid(True, alpha=0.3, color='white', linestyle='--', axis='y')
                
                # 添加数值标签
                for i, (mean, lower, upper) in enumerate(zip(means, ci_lower, ci_upper)):
                    ax2.text(i, mean + (upper - mean) * 0.1, f'{mean:.2f}', 
                            ha='center', va='bottom', color='white', fontweight='bold', fontsize=11)
                    ax2.text(i, upper + (upper - mean) * 0.15, f'[{lower:.2f}, {upper:.2f}]', 
                            ha='center', va='bottom', color='#94a3b8', fontsize=9)
            
            elif model_name in ["Logistic Regression", "Linear Regression"]:
                numeric_cols = df.select_dtypes(include=[np.number]).columns
                x_col = [col for col in numeric_cols if col != y_col][0] if len(numeric_cols) > 1 else numeric_cols[0]
                
                # 重新创建图形，使用暗色主题
                if fig is not None:
                    fig.clear()
                fig, ax = plt.subplots(figsize=(10, 6))
                fig.patch.set_facecolor('#0f172a')
                ax.set_facecolor('#1e293b')
                
                ax.scatter(df[x_col], df[y_col], alpha=0.7, color='#3b82f6', s=80, 
                          edgecolors='white', linewidth=1)
                if model_name == "Linear Regression":
                    z = np.polyfit(df[x_col], df[y_col], 1)
                    p = np.poly1d(z)
                    ax.plot(df[x_col], p(df[x_col]), "r--", alpha=0.9, linewidth=3, 
                           label=f'回归线: y = {z[0]:.2f}x + {z[1]:.2f}')
                    ax.legend(loc='best', facecolor='#1e293b', edgecolor='white', 
                             labelcolor='white', fontsize=10)
                ax.set_xlabel(x_col, color='white', fontsize=11, fontweight='bold')
                ax.set_ylabel(y_col, color='white', fontsize=11, fontweight='bold')
                ax.set_title(f"{model_name} Visualization", fontsize=13, color='white', 
                           pad=15, fontweight='bold')
                ax.tick_params(colors='white', labelsize=10)
                ax.grid(True, alpha=0.3, color='white', linestyle='--')
            
            else:
                # 默认情况：创建通用图表
                print(f"Warning: Unknown model '{model_name}', creating default visualization")
                fig, ax = plt.subplots(figsize=(10, 6))
                fig.patch.set_facecolor('#0f172a')
                ax.set_facecolor('#1e293b')
                
                # 如果有 group 列，显示分组数据
                if "group" in df.columns:
                    groups = df["group"].unique()
                    data_to_plot = [df[df["group"] == g][y_col].dropna() for g in groups]
                    bp = ax.boxplot(data_to_plot, labels=groups, patch_artist=True)
                    colors = ['#10b981', '#3b82f6', '#8b5cf6', '#f59e0b']
                    for i, patch in enumerate(bp['boxes']):
                        patch.set_facecolor(colors[i % len(colors)])
                        patch.set_alpha(0.8)
                        patch.set_edgecolor('white')
                        patch.set_linewidth(1.5)
                else:
                    # 显示 Y 变量的分布
                    ax.hist(df[y_col].dropna(), bins=20, color='#3b82f6', alpha=0.7, edgecolor='white')
                
                ax.set_ylabel(y_col, color='white', fontsize=11, fontweight='bold')
                ax.set_title(f"{model_name} - {y_col} Distribution", fontsize=13, color='white', pad=15, fontweight='bold')
                ax.tick_params(colors='white', labelsize=10)
                ax.grid(True, alpha=0.3, color='white', linestyle='--')
        
            # 确保 fig 已创建
            if fig is None:
                print("ERROR: fig was not created! Creating default figure.")
                fig, ax = plt.subplots(figsize=(10, 6))
                fig.patch.set_facecolor('#0f172a')
                ax.set_facecolor('#1e293b')
                ax.text(0.5, 0.5, f"No visualization available\nfor model: {model_name}", 
                       ha='center', va='center', color='white', fontsize=14)
            
            plt.tight_layout()
            
            # 再次确保背景色正确设置（防止被覆盖）
            fig.patch.set_facecolor('#0f172a')
            if hasattr(fig, 'axes'):
                for ax in fig.axes:
                    if hasattr(ax, 'set_facecolor'):
                        ax.set_facecolor('#1e293b')
            
            # 转换为 base64，明确指定深色背景（不使用透明）
            buffer = io.BytesIO()
            # 关键：facecolor参数必须明确设置为深色，不能依赖fig.get_facecolor()
            plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight', 
                       facecolor='#0f172a',  # 强制深色背景
                       edgecolor='none', 
                       transparent=False,
                       pad_inches=0.1)
            buffer.seek(0)
            img_base64 = base64.b64encode(buffer.read()).decode('utf-8')
            buffer.close()
            plt.close('all')  # 关闭所有图形，释放内存
            
            print(f"Generated visualization base64 length: {len(img_base64)}")
            if len(img_base64) == 0:
                print("WARNING: visualization_base64 is empty!")
            else:
                print(f"✅ Image saved with dark theme (facecolor: #0f172a)")
                print(f"Base64 preview (first 50 chars): {img_base64[:50]}")
                # 验证图片大小
                if len(img_base64) < 1000:
                    print("⚠️ WARNING: Image seems too small, might be empty!")
            
            return img_base64
        except Exception as e:
            print(f"Error generating visualization: {e}")
            import traceback
            traceback.print_exc()
            # 返回空字符串，前端会显示占位符
            return ""
    
    async def _validate_viz_code_with_agent(self, code: str, df: pd.DataFrame, y_col: str) -> tuple:
        """
        Use LLM as Viz Safety Agent to validate visualization code.
        Returns: (is_safe, feedback)
        """
        try:
            # Prepare data summary
            data_summary = {
                "columns": list(df.columns),
                "shape": list(df.shape),
                "y_col": y_col,
                "numeric_columns": list(df.select_dtypes(include=[np.number]).columns),
                "categorical_columns": list(df.select_dtypes(include=['object', 'category']).columns)
            }
            
            validation_prompt = f"""你是可视化代码安全审查专家（Viz Safety Agent）。请检查以下 matplotlib 可视化代码的安全性和正确性。

数据信息：
{json.dumps(data_summary, ensure_ascii=False, indent=2)}

可视化代码：
```python
{code}
```

请检查：
1. 代码中是否包含危险操作？（文件I/O、网络请求、subprocess、eval/exec等）
2. 代码中引用的列名是否存在于数据中？
3. 代码是否正确使用了必要的变量（df, y_col, metrics）？
4. 代码是否有语法错误或不完整？
5. 代码是否正确创建了图形（fig, ax）？

请返回 JSON 格式：
{{
  "is_safe": true/false,
  "issues": [
    {{
      "severity": "critical/warning",
      "issue": "问题描述",
      "line": "问题所在行或代码片段",
      "suggestion": "修改建议"
    }}
  ],
  "overall_feedback": "总体评价和建议"
}}

只返回JSON，不要其他文字。"""
            
            print(f"Agent3: Viz Safety Agent validating code...")
            llm_response = await self.call_ollama(validation_prompt)
            print(f"Agent3: Viz Safety response length: {len(llm_response) if llm_response else 0}")
            
            if llm_response:
                json_start = llm_response.find("{")
                json_end = llm_response.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    validation_result = json.loads(llm_response[json_start:json_end])
                    
                    is_safe = validation_result.get("is_safe", True)
                    issues = validation_result.get("issues", [])
                    overall_feedback = validation_result.get("overall_feedback", "")
                    
                    # Format feedback
                    feedback_lines = []
                    if overall_feedback:
                        feedback_lines.append(overall_feedback)
                    
                    critical_count = 0
                    for issue in issues:
                        severity = issue.get("severity", "warning")
                        description = issue.get("issue", "")
                        line = issue.get("line", "")
                        suggestion = issue.get("suggestion", "")
                        
                        issue_text = f"[{severity.upper()}] {description}"
                        if line:
                            issue_text += f" (Line: {line})"
                        if suggestion:
                            issue_text += f" 建议: {suggestion}"
                        
                        feedback_lines.append(issue_text)
                        
                        if severity == "critical":
                            critical_count += 1
                    
                    # Override is_safe if critical issues found
                    if critical_count > 0:
                        is_safe = False
                    
                    feedback = "\n".join(feedback_lines)
                    print(f"Agent3: ✅ Viz Safety completed - Safe: {is_safe}, Issues: {len(issues)}")
                    return is_safe, feedback
        
        except Exception as e:
            print(f"Agent3: Viz Safety Agent failed: {e}")
            import traceback
            traceback.print_exc()
        
        # Fallback: basic safety check
        dangerous_patterns = ["open(", "write(", "subprocess", "eval(", "exec(", "__import__", "requests.", "urllib"]
        for pattern in dangerous_patterns:
            if pattern in code:
                return False, f"检测到危险操作: {pattern}"
        
        # Check column references
        for col in ["y_col", "df"]:
            if col not in code:
                return False, f"代码中缺少必要变量: {col}"
        
        return True, "基本安全检查通过"


    async def generate_business_explanation(self, metrics: Dict[str, Any], problem: str, model_name: str) -> str:
        """生成业务解释"""
        import json as json_module
        
        class NumpyEncoder(json_module.JSONEncoder):
            def default(self, obj):
                if isinstance(obj, (np.integer, np.int_, np.intc, np.intp, np.int8, np.int16, np.int32, np.int64)):
                    return int(obj)
                elif isinstance(obj, (np.floating, np.float_, np.float16, np.float32, np.float64)):
                    val = float(obj)
                    # 处理无效的浮点数值
                    if np.isinf(val) or np.isnan(val):
                        return None  # 将 inf/nan 转换为 None
                    return val
                elif isinstance(obj, np.bool_) or type(obj).__name__ == 'bool_':
                    return bool(obj)
                elif isinstance(obj, np.ndarray):
                    return obj.tolist()
                elif isinstance(obj, float):
                    # 处理 Python float 类型的 inf/nan
                    if np.isinf(obj) or np.isnan(obj):
                        return None
                return super(NumpyEncoder, self).default(obj)
        
        # 先深度清理所有 NumPy 类型
        def deep_clean_numpy_types(obj):
            """递归清理所有 NumPy 类型"""
            if isinstance(obj, dict):
                return {key: deep_clean_numpy_types(value) for key, value in obj.items()}
            elif isinstance(obj, (list, tuple)):
                return [deep_clean_numpy_types(item) for item in obj]
            elif isinstance(obj, np.bool_) or type(obj).__name__ == 'bool_':
                bool_val = bool(obj.item() if hasattr(obj, 'item') else obj)
                return True if bool_val else False
            elif isinstance(obj, (np.integer, np.int_, np.intc, np.intp, np.int8, np.int16, np.int32, np.int64)):
                return int(obj)
            elif isinstance(obj, (np.floating, np.float_, np.float16, np.float32, np.float64)):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            return obj
        
        metrics_cleaned = deep_clean_numpy_types(metrics)
        
        # 使用编码器序列化再反序列化
        try:
            test_json = json_module.dumps(metrics_cleaned, ensure_ascii=False)
            clean_metrics = json_module.loads(test_json)
        except TypeError:
            try:
                metrics_json = json_module.dumps(metrics_cleaned, cls=NumpyEncoder, ensure_ascii=False)
                clean_metrics = json_module.loads(metrics_json)
            except Exception as e:
                print(f"Warning: JSON serialization failed: {e}")
                clean_metrics = metrics_cleaned
        
        # 最终清理
        def final_clean(obj):
            """最终清理，确保所有 NumPy 类型都被转换"""
            if isinstance(obj, dict):
                return {k: final_clean(v) for k, v in obj.items()}
            elif isinstance(obj, (list, tuple)):
                return [final_clean(item) for item in obj]
            elif isinstance(obj, np.bool_) or type(obj).__name__ == 'bool_':
                result = bool(obj.item() if hasattr(obj, 'item') else obj)
                return True if result else False
            elif isinstance(obj, (np.integer, np.int_, np.intc, np.intp)):
                return int(obj)
            elif isinstance(obj, (np.floating, np.float_, np.float16, np.float32, np.float64)):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            return obj
        
        clean_metrics = final_clean(clean_metrics)
        
        try:
            metrics_str = json_module.dumps(clean_metrics, ensure_ascii=False, indent=2)
        except TypeError:
            try:
                metrics_str = json_module.dumps(clean_metrics, cls=NumpyEncoder, ensure_ascii=False, indent=2)
            except Exception as e:
                print(f"Warning: Final JSON serialization failed: {e}")
                metrics_str = str(clean_metrics)
        
        prompt = f"""你是 Modeling & Interpretation Agent。
请用通俗易懂的中文，面向非统计背景的产品经理，解释以下分析结果：

问题：{problem}
模型：{model_name}
结果：{metrics_str}

请用 3-5 句话解释：
1）我们在分析什么？
2）主要发现是什么（用非技术语言）？
3）这个结果在业务上意味着什么？
4）建议采取什么行动？

只返回解释文本，不要返回 JSON 或其他格式。"""

        try:
            print(f"Agent3: Calling LLM to generate business explanation...")
            explanation = await self.call_ollama(prompt)
            if explanation and explanation.strip():
                print(f"Agent3: ✅ LLM generated business explanation, length: {len(explanation.strip())}")
                return explanation.strip()
            else:
                print(f"Agent3: ⚠️ LLM returned empty business explanation")
        except Exception as e:
            print(f"Agent3: LLM business explanation failed: {e}")
        
        # Fallback: 生成详细解释
        if "t-test" in model_name or "Mann-Whitney" in model_name:
            if clean_metrics.get("significant"):
                return f"我们使用{model_name}比较了两组数据的差异。分析结果显示，两组之间存在显著差异（p={clean_metrics.get('p_value', 'N/A')}）。" \
                       f"组1的平均值为{clean_metrics.get('group1_mean', 'N/A')}，组2的平均值为{clean_metrics.get('group2_mean', 'N/A')}，" \
                       f"均值差为{clean_metrics.get('mean_difference', 'N/A')}（95%置信区间：{clean_metrics.get('ci_95_lower', 'N/A')} 到 {clean_metrics.get('ci_95_upper', 'N/A')}）。" \
                       f"这意味着在统计上，两组之间的差异是显著的，且差异大小为{clean_metrics.get('mean_difference', 'N/A')}。"
            else:
                return f"我们使用{model_name}比较了两组数据的差异。分析结果显示，两组之间没有显著差异（p={clean_metrics.get('p_value', 'N/A')}）。" \
                       f"组1的平均值为{clean_metrics.get('group1_mean', 'N/A')}，组2的平均值为{clean_metrics.get('group2_mean', 'N/A')}。" \
                       f"这意味着在统计上，我们没有足够的证据证明两组之间存在显著差异。"
        elif "ANOVA" in model_name or "Kruskal" in model_name:
            if clean_metrics.get("significant"):
                groups = clean_metrics.get("groups", [])
                means = clean_metrics.get("group_means", clean_metrics.get("group_medians", []))
                return f"我们使用{model_name}比较了{len(groups)}组数据的差异。分析结果显示，至少有一组与其他组存在显著差异（p={clean_metrics.get('p_value', 'N/A')}）。" \
                       f"各组的结果分别为：{', '.join([f'{groups[i]}={means[i]}' for i in range(min(len(groups), len(means)))])}。" \
                       f"这意味着在统计上，不同组之间存在显著差异，需要进一步进行事后检验来确定具体哪些组之间存在差异。"
            else:
                return f"我们使用{model_name}比较了多组数据的差异。分析结果显示，各组之间没有显著差异（p={clean_metrics.get('p_value', 'N/A')}）。" \
                       f"这意味着在统计上，我们没有足够的证据证明不同组之间存在显著差异。"
        
        # 通用fallback：基于模型和指标生成解释
        fallback_explanation = f"我们使用{model_name}进行了统计分析。"
        
        if clean_metrics:
            key_metrics = []
            if "p_value" in clean_metrics:
                key_metrics.append(f"p值={clean_metrics.get('p_value')}")
            if "accuracy" in clean_metrics:
                key_metrics.append(f"准确率={clean_metrics.get('accuracy')}")
            if "r2_score" in clean_metrics:
                key_metrics.append(f"R²={clean_metrics.get('r2_score')}")
            
            if key_metrics:
                fallback_explanation += f" 主要结果：{', '.join(key_metrics)}。"
        
        fallback_explanation += " 详细结果请查看模型指标和可视化图表。建议结合具体业务场景进行解读。"
        
        print(f"Agent3: Using fallback business explanation")
        return fallback_explanation

    async def train(self, pipeline_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """训练模型并生成结果"""
        # 解析数据
        clean_dataset_csv = pipeline_analysis.get("clean_dataset_csv", "")
        df = pd.read_csv(io.StringIO(clean_dataset_csv))
        
        # 获取分析结果
        task_type = pipeline_analysis.get("task_type", "compare_groups")
        y_type = pipeline_analysis.get("y_type", "continuous")
        data_shape = pipeline_analysis.get("data_shape", {})
        
        # 使用LLM选择模型
        problem = pipeline_analysis.get("problem", "")
        model_name = await self.select_model_with_llm(task_type, y_type, data_shape, problem)
        
        # 识别 Y 列
        y_col = None
        if "group" in df.columns and task_type == "compare_groups":
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            y_col = [col for col in numeric_cols if col != "group"][0] if len(numeric_cols) > 1 else numeric_cols[0]
        else:
            y_col = df.columns[-1]
        
        # 训练模型
        metrics = self.train_model(df, model_name, task_type, y_col)
        
        # 深度清理 metrics
        def deep_clean_numpy_types(obj):
            """递归清理所有 NumPy 类型，包括处理 inf/nan"""
            if isinstance(obj, dict):
                return {key: deep_clean_numpy_types(value) for key, value in obj.items()}
            elif isinstance(obj, (list, tuple)):
                return [deep_clean_numpy_types(item) for item in obj]
            elif isinstance(obj, np.bool_) or type(obj).__name__ == 'bool_':
                bool_val = bool(obj.item() if hasattr(obj, 'item') else obj)
                return True if bool_val else False
            elif isinstance(obj, (np.integer, np.int_, np.intc, np.intp)):
                return int(obj)
            elif isinstance(obj, (np.floating, np.float_)):
                val = float(obj)
                # 处理无效的浮点数值（inf, -inf, nan）
                if np.isinf(val) or np.isnan(val):
                    return None  # 将 inf/nan 转换为 None
                return val
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, float):
                # 处理 Python float 类型的 inf/nan
                if np.isinf(obj) or np.isnan(obj):
                    return None
            return obj
        
        metrics_clean = deep_clean_numpy_types(metrics)
        
        # 使用 JSON 编码器验证
        import json as json_module
        class NumpyEncoder(json_module.JSONEncoder):
            def default(self, obj):
                if isinstance(obj, (np.integer, np.int_, np.intc, np.intp)):
                    return int(obj)
                elif isinstance(obj, (np.floating, np.float_)):
                    val = float(obj)
                    # 处理无效的浮点数值
                    if np.isinf(val) or np.isnan(val):
                        return None  # 将 inf/nan 转换为 None
                    return val
                elif isinstance(obj, np.bool_) or type(obj).__name__ == 'bool_':
                    return bool(obj)
                elif isinstance(obj, np.ndarray):
                    return obj.tolist()
                elif isinstance(obj, float):
                    # 处理 Python float 类型的 inf/nan
                    if np.isinf(obj) or np.isnan(obj):
                        return None
                return super(NumpyEncoder, self).default(obj)
        
        try:
            test_json = json_module.dumps(metrics_clean, ensure_ascii=False)
            metrics_clean = json_module.loads(test_json)
        except Exception as e:
            print(f"Warning: JSON serialization failed: {e}")
            metrics_clean = deep_clean_numpy_types(metrics_clean)
        
        # 使用LLM生成可视化
        print(f"Agent3: Generating visualization for model: {model_name}, task_type: {task_type}")
        viz_base64 = await self.generate_visualization_with_llm(df, model_name, task_type, y_col, metrics_clean, problem)
        print(f"Agent3: Generated visualization_base64 length: {len(viz_base64) if viz_base64 else 0}")
        if not viz_base64 or len(viz_base64) == 0:
            print("❌ WARNING: visualization_base64 is empty or None!")
        else:
            print(f"✅ visualization_base64 generated successfully!")
            print(f"   Length: {len(viz_base64)}")
            print(f"   Preview (first 50 chars): {viz_base64[:50]}")
            print(f"   Last 20 chars: {viz_base64[-20:]}")
        
        # 生成业务解释
        problem = pipeline_analysis.get("problem", "")
        print(f"Agent3: Generating business explanation for problem: {problem[:50]}...")
        business_explanation = await self.generate_business_explanation(metrics_clean, problem, model_name)
        
        # 确保业务解释不为空
        if not business_explanation or not business_explanation.strip():
            print(f"Agent3: ⚠️ WARNING: business_explanation is empty, using default")
            business_explanation = f"我们使用{model_name}对问题'{problem}'进行了统计分析。分析结果已生成，请查看模型指标和可视化图表获取详细信息。"
        
        print(f"Agent3: Business explanation generated, length: {len(business_explanation) if business_explanation else 0}")
        print(f"Agent3: Business explanation preview: {business_explanation[:100] if business_explanation else 'None'}...")
        
        # 最终清理：确保没有 inf/nan 值
        def final_clean_for_json(obj):
            """最终清理，确保所有值都是 JSON 可序列化的"""
            if isinstance(obj, dict):
                return {k: final_clean_for_json(v) for k, v in obj.items()}
            elif isinstance(obj, (list, tuple)):
                return [final_clean_for_json(item) for item in obj]
            elif isinstance(obj, (float, np.floating)):
                if np.isinf(obj) or np.isnan(obj):
                    return None
                return float(obj)
            elif isinstance(obj, (int, np.integer)):
                return int(obj)
            elif isinstance(obj, (bool, np.bool_)):
                return bool(obj)
            elif isinstance(obj, str):
                return obj
            return obj
        
        metrics_final = final_clean_for_json(metrics_clean)
        
        # 最终确保返回的数据都是 JSON 可序列化的
        # 将 metrics 转为列表结构，避免前端出现 [object Object]
        metrics_list = []
        for key, value in metrics_final.items() if isinstance(metrics_final, dict) else []:
            # 将嵌套 dict/列表序列化为字符串，便于展示
            display_value = value
            if isinstance(value, (dict, list)):
                try:
                    display_value = json_module.dumps(value, ensure_ascii=False)
                except Exception:
                    display_value = str(value)
            metrics_list.append({
                "key": key,
                "value": display_value,
                "explanation": f"{key} 的含义与该模型相关，请结合上下文解读。"
            })
        if not metrics_list and metrics_final:
            metrics_list.append({
                "key": "summary",
                "value": str(metrics_final),
                "explanation": "模型输出已生成，请展开查看具体指标。"
            })
        
        final_result = {
            "model": model_name,
            "metrics": metrics_list,
            "metrics_raw": metrics_final,
            "visualization_base64": str(viz_base64) if viz_base64 else "",  # 兼容旧前端
            "charts": [],  # 预留给前端 Plotly，可后续填充
            "business_explanation": business_explanation
        }
        
        # 验证 JSON 序列化
        try:
            # 先单独测试 visualization_base64
            test_viz_json = json_module.dumps({"test": str(viz_base64) if viz_base64 else ""}, ensure_ascii=False)
            print(f"✅ visualization_base64 is JSON serializable")
            
            final_json = json_module.dumps(final_result, cls=NumpyEncoder, ensure_ascii=False)
            final_result = json_module.loads(final_json)
            print(f"✅ Final result serialized successfully")
            print(f"   Keys: {list(final_result.keys())}")
            print(f"   visualization_base64 type: {type(final_result.get('visualization_base64'))}")
            viz_len = len(final_result.get('visualization_base64', '') or '')
            print(f"   visualization_base64 length: {viz_len}")
            if viz_len == 0:
                print("   ⚠️ WARNING: visualization_base64 is empty after serialization!")
        except Exception as e:
            print(f"Warning: Final serialization check failed: {e}")
            import traceback
            traceback.print_exc()
            def final_clean(obj):
                """最终清理，确保所有值都是 JSON 可序列化的，包括处理 inf/nan"""
                if isinstance(obj, dict):
                    return {k: final_clean(v) for k, v in obj.items()}
                elif isinstance(obj, (list, tuple)):
                    return [final_clean(item) for item in obj]
                elif isinstance(obj, np.bool_) or type(obj).__name__ == 'bool_':
                    return bool(obj.item() if hasattr(obj, 'item') else obj)
                elif isinstance(obj, (np.integer, np.int_)):
                    return int(obj)
                elif isinstance(obj, (np.floating, np.float_)):
                    val = float(obj)
                    # 处理无效的浮点数值
                    if np.isinf(val) or np.isnan(val):
                        return None
                    return val
                elif isinstance(obj, float):
                    # 处理 Python float 类型的 inf/nan
                    if np.isinf(obj) or np.isnan(obj):
                        return None
                elif isinstance(obj, np.ndarray):
                    return obj.tolist()
                return obj
            
            final_result = {
                "model": model_name,
                "metrics": final_clean(metrics_clean),
                "visualization_base64": str(viz_base64) if viz_base64 else "",
                "business_explanation": business_explanation
            }
        
        return final_result


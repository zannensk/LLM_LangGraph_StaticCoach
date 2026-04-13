"""
Stats Pipeline Builder - Backend API
Production-ready Multi-Agent System with Ollama Integration

Features:
- Input validation and sanitization
- Output filtering for safety
- Structured logging
- Health checks and monitoring
- Graceful error handling
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
import json
import time
import uuid
import traceback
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

# Import agents
from agents.agent1_data_generator import Agent1DataGenerator
from agents.agent2_pipeline_parser import Agent2PipelineParser
from agents.agent3_modeling import Agent3Modeling
from agents.master_agent import MasterAgent
from agents.cache import get_cache
from fastapi.responses import StreamingResponse
from agents.streaming_ollama import StreamingOllamaClient

# Import safety and utilities
from exceptions import (
    StatsBuilderException,
    InputValidationError,
    OllamaConnectionError,
    AgentTimeoutError
)
from middleware.input_validator import InputValidator
from middleware.output_filter import OutputFilter
from utils.logger import get_logger

# Initialize logger
logger = get_logger("api", log_level="INFO")

app = FastAPI(
    title="Stats Pipeline Builder API",
    description="Production-ready multi-agent system for statistical analysis",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests and responses"""
    request_id = str(uuid.uuid4())
    start_time = time.time()
    
    # Log request
    logger.log_request(
        request_id=request_id,
        method=request.method,
        path=request.url.path,
        client=request.client.host if request.client else "unknown"
    )
    
    try:
        response = await call_next(request)
        duration_ms = (time.time() - start_time) * 1000
        
        # Log response
        logger.log_response(
            request_id=request_id,
            status_code=response.status_code,
            duration_ms=duration_ms
        )
        
        # Add request ID to response headers
        response.headers["X-Request-ID"] = request_id
        return response
        
    except Exception as e:
        duration_ms = (time.time() - start_time) * 1000
        logger.log_exception(e, context=f"{request.method} {request.url.path}")
        raise


# Global exception handler
@app.exception_handler(StatsBuilderException)
async def stats_builder_exception_handler(request: Request, exc: StatsBuilderException):
    """Handle custom exceptions"""
    logger.error(
        f"StatsBuilderException: {exc.message}",
        error_type=type(exc).__name__,
        details=exc.details
    )
    
    # Sanitize error message
    safe_message = OutputFilter.sanitize_error_message(exc.message)
    
    return JSONResponse(
        status_code=400 if isinstance(exc, InputValidationError) else 500,
        content={
            "success": False,
            "error": type(exc).__name__,
            "message": safe_message,
            "details": exc.details
        }
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions"""
    logger.warning(
        f"HTTPException: {exc.detail}",
        status_code=exc.status_code
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": "HTTPException",
            "message": str(exc.detail)
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions"""
    logger.log_exception(exc, context=f"{request.method} {request.url.path}")
    
    # In production, don't expose internal error details
    safe_message = "An internal error occurred. Please try again later."
    
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "InternalServerError",
            "message": safe_message
        }
    )

# Initialize agents with environment variable support
import os
ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
ollama_model = os.getenv("OLLAMA_MODEL", "qwen3-coder:30b")  # 默认使用 qwen3-coder:30b

print(f"Initializing agents with Ollama URL: {ollama_url}, Model: {ollama_model}")

agent1 = Agent1DataGenerator(ollama_url=ollama_url, model=ollama_model)
agent2 = Agent2PipelineParser(ollama_url=ollama_url, model=ollama_model)
agent3 = Agent3Modeling(ollama_url=ollama_url, model=ollama_model)
master_agent = MasterAgent(agent1, agent2, agent3)

# 初始化流式Ollama客户端（可选，用于流式响应）
streaming_client = StreamingOllamaClient(ollama_url=ollama_url, model=ollama_model)


class UserInput(BaseModel):
    user_input: Optional[str] = None


class ProblemDefinition(BaseModel):
    problem: str
    variables: Optional[Dict[str, Any]] = None
    dataset_csv: Optional[str] = None


class PipelineAnalysis(BaseModel):
    task_type: Optional[str] = None
    y_type: Optional[str] = None
    data_shape: Optional[Dict[str, Any]] = None
    preprocess_steps: Optional[list] = None
    clean_dataset_csv: Optional[str] = None


@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "message": "Stats Pipeline Builder API",
        "version": "2.0.0",
        "status": "operational",
        "endpoints": {
            "health": "/health",
            "docs": "/api/docs",
            "agent1": "/api/agent1/generate",
            "agent2": "/api/agent2/analyze",
            "agent3": "/api/agent3/train",
            "master": "/api/master/run"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring"""
    try:
        # Check if Ollama is accessible
        import httpx
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(f"{ollama_url}/api/tags", timeout=5.0)
                ollama_status = "connected" if response.status_code == 200 else "error"
            except Exception:
                ollama_status = "disconnected"
        
        # Check cache
        cache = get_cache()
        cache_status = "operational"
        
        health_data = {
            "status": "healthy" if ollama_status == "connected" else "degraded",
            "timestamp": time.time(),
            "services": {
                "ollama": ollama_status,
                "cache": cache_status,
                "api": "operational"
            },
            "config": {
                "ollama_url": ollama_url,
                "ollama_model": ollama_model
            }
        }
        
        logger.info("Health check performed", **health_data)
        return health_data
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "timestamp": time.time(),
            "error": str(e)
        }


@app.post("/api/agent1/generate")
async def agent1_generate(user_input: UserInput):
    """Agent 1: Generate problem definition and synthetic data"""
    try:
        result = await agent1.generate(user_input.user_input)
        return {
            "success": True,
            "data": result,
            "explanation": "问题定义和模拟数据已生成"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/agent2/analyze")
async def agent2_analyze(problem_def: ProblemDefinition):
    """Agent 2: Analyze problem and preprocess data"""
    try:
        result = await agent2.analyze(problem_def.dict())
        return {
            "success": True,
            "data": result,
            "explanation": "问题分析和数据预处理已完成"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/agent3/train")
async def agent3_train(pipeline_analysis: PipelineAnalysis):
    """Agent 3: Train model and generate results"""
    try:
        result = await agent3.train(pipeline_analysis.dict())
        return {
            "success": True,
            "data": result,
            "explanation": "模型训练和结果生成已完成"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/master/run")
async def master_run(user_input: UserInput):
    """Master Agent: Run full pipeline (with caching)"""
    try:
        import traceback
        import json as json_module
        import numpy as np
        
        # 检查缓存
        cache = get_cache()
        # 规范化输入作为缓存键，避免因空格差异导致未命中
        normalized_input = (user_input.user_input or "").strip()
        cache_key = cache._generate_key(normalized_input)
        cached_result = cache.get(cache_key)
        
        if cached_result:
            print(f"Cache: ✅ Returning cached result for master pipeline")
            return {
                "success": True,
                "data": cached_result,
                "explanation": "完整流程执行成功（来自缓存）",
                "cached": True
            }
        
        # 执行pipeline
        result = await master_agent.run_full_pipeline(user_input.user_input)
        
        # 确保返回的数据都是 JSON 可序列化的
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
                return super(NumpyEncoder, self).default(obj)
        
        # 使用编码器序列化再反序列化，确保所有 NumPy 类型都被转换
        try:
            result_json = json_module.dumps(result, cls=NumpyEncoder, ensure_ascii=False)
            result_clean = json_module.loads(result_json)
        except Exception:
            # 如果失败，返回原始结果（应该已经被清理过了）
            result_clean = result
        
        # 保存到缓存
        cache.set(cache_key, result_clean)
        
        return {
            "success": True,
            "data": result_clean,
            "explanation": "完整流程执行成功",
            "cached": False
        }
    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"Master Agent Error: {error_detail}")
        raise HTTPException(
            status_code=500, 
            detail={
                "error": str(e),
                "traceback": error_detail
            }
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)


"""
流式Ollama调用模块：使用流式API提升感知速度
"""
import httpx
import json
from typing import AsyncGenerator, Optional


class StreamingOllamaClient:
    """流式Ollama客户端"""
    
    def __init__(self, ollama_url: str = "http://localhost:11434", model: str = "qwen2.5"):
        self.ollama_url = ollama_url
        self.model = model
        self.client = httpx.AsyncClient(
            timeout=120.0,  # 流式响应可能需要更长时间
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=20)
        )
    
    async def call_ollama_stream(self, prompt: str) -> AsyncGenerator[str, None]:
        """
        流式调用Ollama API
        
        Yields:
            str: 每个token或chunk
        """
        try:
            async with self.client.stream(
                'POST',
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": True,  # 启用流式响应
                }
            ) as response:
                if response.status_code == 200:
                    async for line in response.aiter_lines():
                        if line:
                            try:
                                chunk = json.loads(line)
                                if "response" in chunk:
                                    yield chunk["response"]
                                if chunk.get("done", False):
                                    break
                            except json.JSONDecodeError:
                                continue
                else:
                    raise Exception(f"Ollama API error: {response.status_code}")
        except Exception as e:
            print(f"Streaming Ollama call failed: {e}")
            yield ""
    
    async def call_ollama_stream_collect(self, prompt: str) -> str:
        """
        流式调用Ollama API并收集完整响应
        
        Returns:
            str: 完整的响应文本
        """
        full_response = ""
        async for chunk in self.call_ollama_stream(prompt):
            full_response += chunk
        return full_response
    
    async def call_ollama(self, prompt: str) -> str:
        """
        非流式调用（兼容原有接口）
        """
        return await self.call_ollama_stream_collect(prompt)
    
    async def close(self):
        """关闭客户端"""
        await self.client.aclose()


# 流式响应工具函数
async def stream_response_to_client(response_generator: AsyncGenerator[str, None], send_func):
    """
    将流式响应发送给客户端（用于FastAPI StreamingResponse）
    
    Args:
        response_generator: 流式响应生成器
        send_func: FastAPI的send函数
    """
    async for chunk in response_generator:
        await send_func({
            "type": "http.response.body",
            "body": chunk.encode('utf-8'),
            "more_body": True
        })
    
    # 发送结束标记
    await send_func({
        "type": "http.response.body",
        "body": b"",
        "more_body": False
    })


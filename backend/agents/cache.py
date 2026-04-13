"""
缓存模块：对相同问题缓存结果
"""
import hashlib
import json
import time
from typing import Dict, Any, Optional
from functools import wraps
import os


class ResultCache:
    """结果缓存类"""
    
    def __init__(self, cache_dir: str = ".cache", ttl: int = 3600):
        """
        初始化缓存
        
        Args:
            cache_dir: 缓存目录
            ttl: 缓存过期时间（秒），默认1小时
        """
        self.cache_dir = cache_dir
        self.ttl = ttl
        self.memory_cache: Dict[str, Dict[str, Any]] = {}
        
        # 创建缓存目录
        os.makedirs(cache_dir, exist_ok=True)
    
    def _generate_key(self, *args, **kwargs) -> str:
        """生成缓存键"""
        # 将参数序列化为字符串
        key_data = {
            "args": args,
            "kwargs": kwargs
        }
        key_str = json.dumps(key_data, sort_keys=True, ensure_ascii=False)
        # 使用SHA256生成哈希
        return hashlib.sha256(key_str.encode('utf-8')).hexdigest()
    
    def get(self, key: str) -> Optional[Dict[str, Any]]:
        """获取缓存"""
        # 先检查内存缓存
        if key in self.memory_cache:
            cached = self.memory_cache[key]
            if time.time() - cached["timestamp"] < self.ttl:
                print(f"Cache: ✅ Memory cache hit for key: {key[:16]}...")
                return cached["data"]
            else:
                # 过期，删除
                del self.memory_cache[key]
        
        # 检查文件缓存
        cache_file = os.path.join(self.cache_dir, f"{key}.json")
        if os.path.exists(cache_file):
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    cached = json.load(f)
                    if time.time() - cached["timestamp"] < self.ttl:
                        print(f"Cache: ✅ File cache hit for key: {key[:16]}...")
                        # 加载到内存缓存
                        self.memory_cache[key] = cached
                        return cached["data"]
                    else:
                        # 过期，删除文件
                        os.remove(cache_file)
            except Exception as e:
                print(f"Cache: ⚠️ Failed to read cache file: {e}")
        
        return None
    
    def set(self, key: str, data: Dict[str, Any]):
        """设置缓存"""
        cached = {
            "data": data,
            "timestamp": time.time()
        }
        
        # 保存到内存缓存
        self.memory_cache[key] = cached
        
        # 保存到文件缓存
        cache_file = os.path.join(self.cache_dir, f"{key}.json")
        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cached, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Cache: ⚠️ Failed to write cache file: {e}")
    
    def clear(self):
        """清空缓存"""
        self.memory_cache.clear()
        # 删除所有缓存文件
        try:
            for filename in os.listdir(self.cache_dir):
                if filename.endswith('.json'):
                    os.remove(os.path.join(self.cache_dir, filename))
        except Exception as e:
            print(f"Cache: ⚠️ Failed to clear cache files: {e}")


# 全局缓存实例
_global_cache = ResultCache()


def cached(cache_key_func=None, ttl: int = 3600):
    """
    缓存装饰器
    
    Args:
        cache_key_func: 自定义缓存键生成函数，接收函数参数
        ttl: 缓存过期时间（秒）
    
    Usage:
        @cached(cache_key_func=lambda user_input, **kwargs: user_input)
        async def generate(user_input: str):
            ...
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 生成缓存键
            if cache_key_func:
                cache_key = cache_key_func(*args, **kwargs)
            else:
                # 默认使用第一个参数（通常是user_input）
                cache_key = str(args[0] if args else "") + str(kwargs)
            
            cache_key_hash = hashlib.sha256(str(cache_key).encode('utf-8')).hexdigest()
            
            # 检查缓存
            cached_result = _global_cache.get(cache_key_hash)
            if cached_result is not None:
                print(f"Cache: ✅ Using cached result for {func.__name__}")
                return cached_result
            
            # 执行函数
            print(f"Cache: ⏳ Computing result for {func.__name__} (not cached)")
            result = await func(*args, **kwargs)
            
            # 保存到缓存
            _global_cache.set(cache_key_hash, result)
            
            return result
        
        return wrapper
    return decorator


def get_cache() -> ResultCache:
    """获取全局缓存实例"""
    return _global_cache


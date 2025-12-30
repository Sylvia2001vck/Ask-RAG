"""
缓存机制模块
"""
import hashlib
import json
import time
from typing import Optional, Any, Dict
from functools import wraps
from config import config
from logger_config import logger


class SimpleCache:
    """简单的内存缓存实现"""
    
    def __init__(self, max_size: int = 1000, ttl: int = 3600):
        """
        初始化缓存
        
        Args:
            max_size: 最大缓存条目数
            ttl: 缓存过期时间（秒）
        """
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.max_size = max_size
        self.ttl = ttl
        self.access_times: Dict[str, float] = {}
    
    def _generate_key(self, *args, **kwargs) -> str:
        """生成缓存键"""
        key_data = {
            'args': args,
            'kwargs': sorted(kwargs.items())
        }
        key_str = json.dumps(key_data, sort_keys=True, ensure_ascii=False)
        return hashlib.md5(key_str.encode('utf-8')).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        """
        获取缓存值
        
        Args:
            key: 缓存键
            
        Returns:
            缓存值，如果不存在或已过期则返回None
        """
        if key not in self.cache:
            return None
        
        entry = self.cache[key]
        current_time = time.time()
        
        # 检查是否过期
        if current_time - entry['timestamp'] > self.ttl:
            del self.cache[key]
            if key in self.access_times:
                del self.access_times[key]
            logger.debug(f"Cache entry expired: {key}")
            return None
        
        # 更新访问时间
        self.access_times[key] = current_time
        return entry['value']
    
    def set(self, key: str, value: Any) -> None:
        """
        设置缓存值
        
        Args:
            key: 缓存键
            value: 缓存值
        """
        # 如果缓存已满，删除最久未访问的条目
        if len(self.cache) >= self.max_size and key not in self.cache:
            # 找到最久未访问的条目
            oldest_key = min(self.access_times.items(), key=lambda x: x[1])[0]
            del self.cache[oldest_key]
            del self.access_times[oldest_key]
            logger.debug(f"Cache evicted: {oldest_key}")
        
        self.cache[key] = {
            'value': value,
            'timestamp': time.time()
        }
        self.access_times[key] = time.time()
        logger.debug(f"Cache set: {key}")
    
    def clear(self) -> None:
        """清空缓存"""
        self.cache.clear()
        self.access_times.clear()
        logger.info("Cache cleared")
    
    def stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        return {
            'size': len(self.cache),
            'max_size': self.max_size,
            'ttl': self.ttl
        }


# 全局缓存实例
_cache = SimpleCache(
    max_size=config.cache_max_size,
    ttl=config.cache_ttl
) if config.cache_enabled else None


def cached(func):
    """
    缓存装饰器
    
    使用示例:
        @cached
        def expensive_function(query: str):
            # 耗时操作
            return result
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not config.cache_enabled or _cache is None:
            return func(*args, **kwargs)
        
        # 生成缓存键
        cache_key = _cache._generate_key(func.__name__, *args, **kwargs)
        
        # 尝试从缓存获取
        cached_value = _cache.get(cache_key)
        if cached_value is not None:
            logger.debug(f"Cache hit for {func.__name__}")
            return cached_value
        
        # 执行函数并缓存结果
        logger.debug(f"Cache miss for {func.__name__}")
        result = func(*args, **kwargs)
        _cache.set(cache_key, result)
        return result
    
    return wrapper


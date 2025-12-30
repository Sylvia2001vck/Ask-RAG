"""
统一配置管理模块
"""
import os
from typing import Optional
from dataclasses import dataclass


@dataclass
class Config:
    """应用配置类"""
    # API Keys (从环境变量读取)
    hkgai_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    serpapi_api_key: Optional[str] = None
    
    # ChromaDB配置
    chroma_path: str = "chroma_store"
    embedding_model: str = "BAAI/bge-large-zh"
    
    # HKGAI配置
    hkgai_base_url: str = "https://oneapi.hkgai.net/v1"
    hkgai_model: str = "HKGAI-V1"
    hkgai_max_tokens: int = 1000
    hkgai_temperature: float = 0.7
    
    # OpenAI配置
    openai_vision_model: str = "gpt-4o-mini"
    
    # 检索配置
    default_top_k: int = 5
    bm25_vector_weight_factual: float = 0.5
    bm25_vector_weight_fictional: float = 0.7
    
    # PDF配置
    pdf_max_chars: int = 8000
    
    # 缓存配置
    cache_enabled: bool = True
    cache_ttl: int = 3600  # 秒
    cache_max_size: int = 1000
    
    # 日志配置
    log_level: str = "INFO"
    log_file: Optional[str] = "rag_system.log"
    
    @classmethod
    def from_env(cls) -> 'Config':
        """从环境变量加载配置，如果环境变量未设置，尝试从api_keys.py加载"""
        # 尝试从api_keys.py加载默认密钥
        try:
            from api_keys import HKGAI_API_KEY as DEFAULT_HKGAI_KEY, SERPAPI_API_KEY as DEFAULT_SERPAPI_KEY, OPENAI_API_KEY as DEFAULT_OPENAI_KEY
        except ImportError:
            # 如果api_keys.py不存在，使用None
            DEFAULT_HKGAI_KEY = None
            DEFAULT_SERPAPI_KEY = None
            DEFAULT_OPENAI_KEY = None
        
        # 优先使用环境变量，如果未设置则使用api_keys.py中的默认值
        hkgai_key = os.getenv("HKGAI_API_KEY") or DEFAULT_HKGAI_KEY
        serpapi_key = os.getenv("SERPAPI_API_KEY") or DEFAULT_SERPAPI_KEY
        openai_key = os.getenv("OPENAI_API_KEY") or DEFAULT_OPENAI_KEY
        
        return cls(
            hkgai_api_key=hkgai_key,
            openai_api_key=openai_key,
            serpapi_api_key=serpapi_key,
            chroma_path=os.getenv("CHROMA_PATH", "chroma_store"),
            embedding_model=os.getenv("EMBEDDING_MODEL", "BAAI/bge-large-zh"),
            hkgai_base_url=os.getenv("HKGAI_BASE_URL", "https://oneapi.hkgai.net/v1"),
            hkgai_model=os.getenv("HKGAI_MODEL", "HKGAI-V1"),
            hkgai_max_tokens=int(os.getenv("HKGAI_MAX_TOKENS", "1000")),
            hkgai_temperature=float(os.getenv("HKGAI_TEMPERATURE", "0.7")),
            openai_vision_model=os.getenv("OPENAI_VISION_MODEL", "gpt-4o-mini"),
            default_top_k=int(os.getenv("DEFAULT_TOP_K", "5")),
            pdf_max_chars=int(os.getenv("PDF_MAX_CHARS", "8000")),
            cache_enabled=os.getenv("CACHE_ENABLED", "true").lower() == "true",
            cache_ttl=int(os.getenv("CACHE_TTL", "3600")),
            cache_max_size=int(os.getenv("CACHE_MAX_SIZE", "1000")),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            log_file=os.getenv("LOG_FILE", "rag_system.log"),
        )
    
    def validate(self) -> None:
        """验证必需的配置项"""
        if not self.hkgai_api_key:
            raise ValueError("HKGAI_API_KEY is required. Please set it as an environment variable.")


# 全局配置实例
config = Config.from_env()


"""
RAG系统测试文件
"""
import unittest
import os
from unittest.mock import Mock, patch, MagicMock
import sys

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import Config, config
from utils import detect_language, extract_text_from_pdf
from clients import HKGAIClient, GoogleSearchClient
from intent_classifier import IntentClassifier, select_data_sources
from retrieval import search_top_matches_parallel, build_local_context
from cache import SimpleCache, cached


class TestConfig(unittest.TestCase):
    """配置模块测试"""
    
    def test_config_from_env(self):
        """测试从环境变量加载配置"""
        cfg = Config.from_env()
        self.assertIsNotNone(cfg)
        self.assertEqual(cfg.chroma_path, os.getenv("CHROMA_PATH", "chroma_store"))
    
    def test_config_validation(self):
        """测试配置验证"""
        cfg = Config(hkgai_api_key=None)
        with self.assertRaises(ValueError):
            cfg.validate()


class TestLanguageDetection(unittest.TestCase):
    """语言检测测试"""
    
    def test_detect_chinese(self):
        """测试中文检测"""
        result = detect_language("你好，世界")
        self.assertEqual(result, 'zh')
    
    def test_detect_english(self):
        """测试英文检测"""
        result = detect_language("Hello, world")
        self.assertEqual(result, 'en')
    
    def test_detect_empty(self):
        """测试空字符串"""
        result = detect_language("")
        self.assertEqual(result, 'zh')  # 默认返回中文


class TestIntentClassifier(unittest.TestCase):
    """意图分类测试"""
    
    def setUp(self):
        """设置测试环境"""
        self.classifier = IntentClassifier()
    
    def test_select_data_sources_factual(self):
        """测试事实查询数据源选择"""
        sources = select_data_sources('factual_query')
        self.assertTrue(sources['local_kb'])
        self.assertFalse(sources['fictional_kb'])
        self.assertFalse(sources['online_search'])
    
    def test_select_data_sources_realtime(self):
        """测试实时信息数据源选择"""
        sources = select_data_sources('realtime_info')
        self.assertTrue(sources['online_search'])
        self.assertTrue(sources['local_kb'])
    
    def test_select_data_sources_fictional(self):
        """测试虚构内容数据源选择"""
        sources = select_data_sources('fictional_content')
        self.assertTrue(sources['fictional_kb'])
        self.assertFalse(sources['local_kb'])


class TestCache(unittest.TestCase):
    """缓存测试"""
    
    def setUp(self):
        """设置测试环境"""
        self.cache = SimpleCache(max_size=10, ttl=60)
    
    def test_cache_set_get(self):
        """测试缓存设置和获取"""
        self.cache.set("test_key", "test_value")
        value = self.cache.get("test_key")
        self.assertEqual(value, "test_value")
    
    def test_cache_expiration(self):
        """测试缓存过期"""
        self.cache = SimpleCache(max_size=10, ttl=0)  # 立即过期
        self.cache.set("test_key", "test_value")
        value = self.cache.get("test_key")
        self.assertIsNone(value)
    
    def test_cache_eviction(self):
        """测试缓存淘汰"""
        self.cache = SimpleCache(max_size=2, ttl=60)
        self.cache.set("key1", "value1")
        self.cache.set("key2", "value2")
        self.cache.set("key3", "value3")  # 应该淘汰一个
        self.assertEqual(len(self.cache.cache), 2)
    
    def test_cached_decorator(self):
        """测试缓存装饰器"""
        call_count = [0]
        
        @cached
        def test_function(x):
            call_count[0] += 1
            return x * 2
        
        # 第一次调用
        result1 = test_function(5)
        self.assertEqual(result1, 10)
        self.assertEqual(call_count[0], 1)
        
        # 第二次调用（应该使用缓存）
        result2 = test_function(5)
        self.assertEqual(result2, 10)
        self.assertEqual(call_count[0], 1)  # 不应该再次调用


class TestRetrieval(unittest.TestCase):
    """检索模块测试"""
    
    def test_build_local_context_zh(self):
        """测试构建中文上下文"""
        docs = [
            {
                "namespace": "hk_static",
                "content": "测试内容",
                "metadata": {"title": "测试标题"}
            }
        ]
        context = build_local_context(docs, 'zh')
        self.assertIn("测试内容", context)
        self.assertIn("本地知识库", context)
    
    def test_build_local_context_en(self):
        """测试构建英文上下文"""
        docs = [
            {
                "namespace": "fictional_kb",
                "content": "Test content",
                "metadata": {"title": "Test title"}
            }
        ]
        context = build_local_context(docs, 'en')
        self.assertIn("Test content", context)
        self.assertIn("Fictional Knowledge Base", context)


class TestClients(unittest.TestCase):
    """客户端测试"""
    
    @patch('clients.requests.post')
    def test_hkgai_client_success(self, mock_post):
        """测试HKGAI客户端成功调用"""
        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{
                "message": {
                    "content": "测试回答"
                }
            }]
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response
        
        client = HKGAIClient()
        result = client.chat("系统提示", "用户提示")
        self.assertIn("content", result)
    
    @patch('clients.requests.get')
    def test_google_search_client(self, mock_get):
        """测试Google搜索客户端"""
        mock_response = Mock()
        mock_response.json.return_value = {
            "organic_results": [
                {
                    "title": "测试标题",
                    "snippet": "测试摘要",
                    "link": "https://test.com"
                }
            ]
        }
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        client = GoogleSearchClient()
        results = client.search("测试查询")
        self.assertGreater(len(results), 0)
        self.assertIn("title", results[0])


if __name__ == '__main__':
    # 设置测试环境变量
    os.environ.setdefault('HKGAI_API_KEY', 'test_key')
    os.environ.setdefault('OPENAI_API_KEY', 'test_key')
    os.environ.setdefault('SERPAPI_API_KEY', 'test_key')
    
    unittest.main()


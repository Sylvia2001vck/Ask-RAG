"""
API客户端模块
"""
import os
import base64
import requests
from typing import Optional, List, Dict
from config import config
from logger_config import logger

# ============ 可选：OpenAI 多模态（图片） ============
try:
    from openai import OpenAI
    _openai_available = True
except ImportError:
    _openai_available = False


class HKGAIClient:
    """
    使用 HKGAI-V1 生成最终回答。
    """
    def __init__(self):
        config.validate()  # 验证配置
        self.base_url = config.hkgai_base_url
        self.api_key = config.hkgai_api_key
        self.model_id = config.hkgai_model
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        logger.info("HKGAI client initialized")

    def chat(self, system_prompt: str, user_prompt: str,
             max_tokens: Optional[int] = None, temperature: Optional[float] = None):
        """
        调用HKGAI API生成回答
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            max_tokens: 最大token数
            temperature: 温度参数
            
        Returns:
            包含content和raw的字典，或包含error的字典
        """
        max_tokens = max_tokens or config.hkgai_max_tokens
        temperature = temperature if temperature is not None else config.hkgai_temperature
        
        endpoint = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model_id,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "max_tokens": max_tokens,
            "temperature": temperature
        }
        
        try:
            logger.debug(f"Calling HKGAI API: {endpoint}")
            response = requests.post(endpoint, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            try:
                choices = data.get("choices", [])
                if choices:
                    message = choices[0].get("message", {})
                    content = (message.get("content") or "").strip()
                    logger.info("HKGAI API call successful")
                    return {"content": content, "raw": data}
            except Exception as e:
                logger.error(f"Error parsing HKGAI response: {e}")
                return {"content": "", "raw": data}
        except requests.exceptions.Timeout:
            error_msg = "HKGAI API request timeout"
            logger.error(error_msg)
            return {"error": error_msg}
        except requests.exceptions.RequestException as e:
            error_msg = f"HKGAI API request failed: {str(e)}"
            logger.error(error_msg)
            return {"error": error_msg}
        except Exception as e:
            error_msg = f"Unexpected error in HKGAI client: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return {"error": error_msg}


class VisionClient:
    """
    使用 OpenAI 多模态模型对图片生成描述。
    """
    def __init__(self):
        if not _openai_available:
            raise RuntimeError("未安装 openai 库，请先运行: pip install openai")
        
        config.validate()
        api_key = config.openai_api_key
        if not api_key:
            raise RuntimeError("未设置 OPENAI_API_KEY 环境变量")
        
        self.client = OpenAI(api_key=api_key)
        self.model = config.openai_vision_model
        logger.info(f"Vision client initialized with model: {self.model}")

    @staticmethod
    def _encode_image_b64(path: str) -> str:
        """将图片编码为base64"""
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()

    def describe_image(self, image_path: str) -> str:
        """
        描述图片内容
        
        Args:
            image_path: 图片路径
            
        Returns:
            图片描述文本
        """
        if not os.path.exists(image_path):
            error_msg = f"未找到图片文件: {image_path}"
            logger.error(error_msg)
            raise FileNotFoundError(error_msg)

        try:
            # 检测图片格式
            file_ext = os.path.splitext(image_path)[1].lower()
            mime_type = {
                '.png': 'image/png',
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg',
                '.gif': 'image/gif',
                '.webp': 'image/webp'
            }.get(file_ext, 'image/png')
            
            image_b64 = self._encode_image_b64(image_path)
            image_url = f"data:{mime_type};base64,{image_b64}"
            prompt = "请用简洁中文描述这张图片中与理解问题有关的关键信息。"

            logger.debug(f"Describing image: {image_path}")
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": image_url
                                }
                            }
                        ],
                    }
                ],
                max_tokens=300
            )

            description = resp.choices[0].message.content.strip()
            logger.info("Image description generated successfully")
            return description
        except Exception as e:
            error_msg = f"图片描述失败: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return f"（图片描述失败：{error_msg}）"


class GoogleSearchClient:
    """
    使用 SerpAPI 调用 Google 搜索。
    """
    def __init__(self):
        config.validate()
        self.api_key = config.serpapi_api_key
        if not self.api_key:
            raise RuntimeError("未找到环境变量 SERPAPI_API_KEY，请先配置。")
        self.url = "https://serpapi.com/search"
        logger.info("Google Search client initialized")

    def search(self, query: str, num_results: int = 5) -> List[Dict[str, str]]:
        """
        执行Google搜索，返回结构化结果
        
        Args:
            query: 搜索查询
            num_results: 返回结果数量
            
        Returns:
            搜索结果列表，每个结果包含title、snippet、link
        """
        params = {
            "q": query,
            "engine": "google",
            "api_key": self.api_key,
            "num": num_results
        }
        try:
            logger.debug(f"Searching Google: {query}")
            res = requests.get(self.url, params=params, timeout=10)
            res.raise_for_status()
            data = res.json()
            results = data.get("organic_results", [])
            
            formatted_results = []
            for r in results[:num_results]:
                formatted_results.append({
                    'title': r.get("title", ""),
                    'snippet': r.get("snippet", ""),
                    'link': r.get("link", "")
                })
            logger.info(f"Google search returned {len(formatted_results)} results")
            return formatted_results
        except requests.exceptions.Timeout:
            error_msg = "Google search timeout"
            logger.error(error_msg)
            return [{'error': error_msg}]
        except requests.exceptions.RequestException as e:
            error_msg = f"Google搜索失败: {str(e)}"
            logger.error(error_msg)
            return [{'error': error_msg}]
        except Exception as e:
            error_msg = f"Unexpected error in Google search: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return [{'error': error_msg}]
    
    def search_text(self, query: str) -> str:
        """返回纯文本格式的搜索结果（向后兼容）"""
        results = self.search(query)
        if results and 'error' in results[0]:
            return results[0]['error']
        snippets = [r.get('snippet', '') for r in results if r.get('snippet')]
        return "\n".join(snippets) if snippets else "（网络搜索没有找到有效结果。）"


"""
意图分类模块（修改版：只要输入PDF文件路径就强制开启PDF数据源）
"""
from typing import Dict, Optional
from clients import HKGAIClient
from utils import detect_language
from logger_config import logger


class IntentClassifier:
    """
    意图分类器：
    1. factual_query: 事实查询
    2. realtime_info: 实时信息
    3. fictional_content: 虚构内容
    4. general_chat: 一般对话
    """
    def __init__(self, llm_client=None):
        self.llm_client = llm_client or HKGAIClient()

    def classify_intent(self, question: str, language: Optional[str] = None) -> str:
        if language is None:
            language = detect_language(question)

        if language == 'zh':
            system_prompt = (
                "你是一个意图分类专家，请根据用户问题判断其意图类型：\n"
                "1. factual_query 2. realtime_info 3. fictional_content 4. general_chat"
                "请只返回意图类型名称，不要其他内容。"
            )
            user_prompt = f"用户问题：{question}\n请判断意图类型："
        else:
            system_prompt = (
                "You are an intent classification expert. "
                "Classify the user's question as: factual_query, realtime_info, fictional_content, general_chat.\n"
                "Return only the intent type name."
            )
            user_prompt = f"User question: {question}\nIntent type:"

        try:
            logger.debug(f"Classifying intent for question: {question[:50]}...")
            result = self.llm_client.chat(system_prompt, user_prompt, max_tokens=50, temperature=0.1)
            intent = result.get("content", "").strip().lower()
            valid_intents = ['factual_query', 'realtime_info', 'fictional_content', 'general_chat']
            for valid in valid_intents:
                if valid in intent:
                    logger.info(f"Intent classified as: {valid}")
                    return valid
            logger.warning(f"Invalid intent from LLM: {intent}, using keyword fallback")
            return self._classify_by_keywords(question, language)
        except Exception as e:
            logger.error(f"Error in intent classification: {e}", exc_info=True)
            return self._classify_by_keywords(question, language)

    def _classify_by_keywords(self, question: str, language: str) -> str:
        question_lower = question.lower()
        realtime_keywords = ['今天', '现在', '今日', '本周', '天气', '气温', '新闻', '股市', '汇率',
                             '比赛', '比分', '疫情', '最新', '实时', 'today', 'now', 'weather',
                             'news', 'stock', 'current']
        if any(kw in question_lower for kw in realtime_keywords):
            logger.debug("Intent classified as realtime_info (keyword)")
            return 'realtime_info'

        fictional_keywords = ['小说', '故事', '角色', '情节', '电影', '电视剧', '虚构',
                              'novel', 'story', 'character', 'plot', 'movie', 'fictional']
        if any(kw in question_lower for kw in fictional_keywords):
            logger.debug("Intent classified as fictional_content (keyword)")
            return 'fictional_content'

        logger.debug("Intent classified as factual_query (default)")
        return 'factual_query'


def select_data_sources(intent: str, pdf_path: Optional[str] = None, image_path: Optional[str] = None) -> Dict[str, bool]:
    """
    数据源选择：只要有 pdf_path 就开启 pdf 数据源；只要有 image_path 就开启 image 数据源
    """
    sources = {
        'local_kb': False,
        'fictional_kb': False,
        'online_search': False,
        'pdf': False,
        'image': False
    }

    # 强制启用文件数据源
    if pdf_path:
        sources['pdf'] = True
        logger.debug("PDF 路径已提供，强制开启 pdf 数据源")
    if image_path:
        sources['image'] = True
        logger.debug("图片路径已提供，开启 image 数据源")

    # 常规意图逻辑
    if intent == 'factual_query':
        sources['local_kb'] = True
    elif intent == 'realtime_info':
        sources['local_kb'] = True
        sources['online_search'] = True
    elif intent == 'fictional_content':
        sources['fictional_kb'] = True
    elif intent == 'general_chat':
        sources['local_kb'] = True

    logger.debug(f"Data sources selected: {sources}")
    return sources

"""
工具函数模块
"""
import os
import re
from typing import Optional
from config import config
from logger_config import logger

# ============ 可选：PDF 解析 ============
try:
    import PyPDF2
    _pdf_available = True
except ImportError:
    _pdf_available = False

# ============ 可选：语言检测 ============
try:
    from langdetect import detect, DetectorFactory
    DetectorFactory.seed = 0  # 确保结果一致性
    _langdetect_available = True
except ImportError:
    _langdetect_available = False


def extract_text_from_pdf(pdf_path: str, max_chars: Optional[int] = None) -> str:
    """
    从 PDF 中提取文本并截断到 max_chars 字符。
    
    Args:
        pdf_path: PDF文件路径
        max_chars: 最大字符数，默认使用配置值
        
    Returns:
        提取的文本内容
        
    Raises:
        RuntimeError: 如果未安装PyPDF2
        FileNotFoundError: 如果PDF文件不存在
    """
    if not _pdf_available:
        error_msg = "未安装 PyPDF2，请先运行: pip install PyPDF2"
        logger.error(error_msg)
        raise RuntimeError(error_msg)

    if not os.path.exists(pdf_path):
        error_msg = f"未找到 PDF 文件: {pdf_path}"
        logger.error(error_msg)
        raise FileNotFoundError(error_msg)

    max_chars = max_chars or config.pdf_max_chars
    
    try:
        logger.debug(f"Extracting text from PDF: {pdf_path}")
        reader = PyPDF2.PdfReader(pdf_path)
        texts = []
        
        for page_num, page in enumerate(reader.pages):
            try:
                t = page.extract_text()
                if t:
                    texts.append(t)
            except Exception as e:
                logger.warning(f"Failed to extract text from page {page_num + 1}: {e}")
                continue

        full_text = "\n".join(texts)
        
        if not full_text.strip():
            logger.warning(f"No text extracted from PDF: {pdf_path}")
            return "（无法从该 PDF 中提取到可用文本。）"

        if len(full_text) > max_chars:
            logger.info(f"PDF text truncated from {len(full_text)} to {max_chars} characters")
            return full_text[:max_chars] + "\n……（PDF 内容过长，已截断，仅节选部分）"
        
        logger.info(f"Successfully extracted {len(full_text)} characters from PDF")
        return full_text
    except Exception as e:
        error_msg = f"PDF提取失败: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise RuntimeError(error_msg)


def detect_language(text: str) -> str:
    """
    检测文本语言，返回 'zh' (中文) 或 'en' (英文)
    如果检测失败，默认返回 'zh'
    
    Args:
        text: 待检测的文本
        
    Returns:
        'zh' 或 'en'
    """
    if not text or not text.strip():
        logger.warning("Empty text provided for language detection")
        return 'zh'
    
    if not _langdetect_available:
        # 简单启发式规则：如果包含中文字符，认为是中文
        if re.search(r'[\u4e00-\u9fff]', text):
            logger.debug("Language detected as Chinese (heuristic)")
            return 'zh'
        logger.debug("Language detected as English (heuristic)")
        return 'en'
    
    try:
        lang = detect(text)
        # langdetect返回的是ISO 639-1代码
        if lang in ['zh-cn', 'zh-tw', 'zh']:
            logger.debug(f"Language detected as Chinese: {lang}")
            return 'zh'
        elif lang == 'en':
            logger.debug(f"Language detected as English: {lang}")
            return 'en'
        else:
            # 其他语言，根据中文字符判断
            if re.search(r'[\u4e00-\u9fff]', text):
                logger.debug(f"Language detected as Chinese (fallback for {lang})")
                return 'zh'
            logger.debug(f"Language detected as English (fallback for {lang})")
            return 'en'
    except Exception as e:
        logger.warning(f"Language detection failed: {e}, using heuristic")
        # 检测失败，使用启发式规则
        if re.search(r'[\u4e00-\u9fff]', text):
            return 'zh'
        return 'en'


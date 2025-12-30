"""
Askπ - RAG系統網頁版
基於Streamlit構建的智能問答系統
"""
import streamlit as st
import os
import tempfile
from pathlib import Path
from rag_main import rag_answer
from logger_config import logger

# 页面配置
st.set_page_config(
    page_title="Askπ - 智能問答系統 | Intelligent Q&A System",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 語言文本字典
TEXTS = {
    'zh-HK': {
        'title': 'Askπ',
        'subtitle': '智能問答系統 | 支援文本、PDF、圖片多模態輸入',
        'sidebar_title': '📋 功能說明',
        'sidebar_content': """
        **Askπ** 是一個智能問答系統，支援：
        
        - 📝 **文本問答**：直接輸入問題
        - 📄 **PDF文檔**：上傳PDF檔案進行問答
        - 🖼️ **圖片分析**：上傳圖片進行視覺問答
        
        **系統特性**：
        - ✅ 雙語支援（中英文）
        - ✅ 實時資訊檢索
        - ✅ 本地知識庫檢索
        - ✅ 虛構內容識別
        - ✅ 智能意圖分類
        """,
        'settings': '⚙️ 設定',
        'show_history': '顯示對話歷史',
        'clear_history': '🗑️ 清空歷史',
        'input_question': '💬 輸入問題',
        'question_placeholder': '請輸入您的問題：',
        'question_hint': '例如：今天香港的天氣怎麼樣？\n或者：簡單介紹Sereleia',
        'upload_files': '📎 上傳檔案（可選）',
        'upload_pdf': '上傳PDF文檔',
        'pdf_help': '支援PDF格式文檔',
        'upload_image': '上傳圖片',
        'image_help': '支援PNG、JPG、JPEG、GIF、WEBP格式',
        'uploaded': '✅ 已上傳',
        'current_pdf': '📄 當前PDF',
        'current_image': '🖼️ 當前圖片',
        'remove_pdf': '🗑️ 移除PDF',
        'remove_image': '🗑️ 移除圖片',
        'image_preview': '圖片預覽',
        'submit': '🚀 提交問題',
        'current_status': '📊 當前狀態',
        'no_pdf': '📄 未上傳PDF',
        'no_image': '🖼️ 未上傳圖片',
        'conversation_count': '對話輪數',
        'thinking': '🤔 正在思考中，請稍候...',
        'processing_pdf': '📄 正在處理PDF',
        'processing_image': '🖼️ 正在處理圖片',
        'answer': '💡 回答',
        'file_not_found': '❌ 檔案未找到',
        'file_not_found_hint': '💡 提示：請確保檔案已正確上傳',
        'openai_key_error': '❌ 圖片分析功能需要配置 OPENAI_API_KEY',
        'openai_key_hint': '💡 提示：圖片分析功能是可選的，可以繼續使用文本和PDF功能',
        'pypdf2_error': '❌ PDF處理功能需要安裝 PyPDF2',
        'pypdf2_hint': '💡 提示：請運行 pip install PyPDF2',
        'runtime_error': '❌ 運行時錯誤',
        'general_error': '❌ 處理問題時出錯',
        'error_hint': '💡 提示：請檢查API密鑰配置和網絡連接',
        'view_error': '查看詳細錯誤資訊',
        'no_question': '⚠️ 請輸入問題後再提交',
        'chat_history': '📜 對話歷史',
        'question_label': '問題',
        'answer_label': '回答',
        'footer_line1': 'Askπ - 智能問答系統 | Powered by RAG Technology',
        'footer_line2': '支援多模態輸入 | 實時資訊檢索 | 本地知識庫'
    },
    'en': {
        'title': 'Askπ',
        'subtitle': 'Intelligent Q&A System | Supports Text, PDF, and Image Multimodal Input',
        'sidebar_title': '📋 Features',
        'sidebar_content': """
        **Askπ** is an intelligent Q&A system that supports:
        
        - 📝 **Text Q&A**: Direct question input
        - 📄 **PDF Documents**: Upload PDF files for Q&A
        - 🖼️ **Image Analysis**: Upload images for visual Q&A
        
        **System Features**:
        - ✅ Bilingual support (Chinese & English)
        - ✅ Real-time information retrieval
        - ✅ Local knowledge base retrieval
        - ✅ Fictional content recognition
        - ✅ Intelligent intent classification
        """,
        'settings': '⚙️ Settings',
        'show_history': 'Show conversation history',
        'clear_history': '🗑️ Clear history',
        'input_question': '💬 Enter Question',
        'question_placeholder': 'Please enter your question:',
        'question_hint': 'e.g., What is the weather in Hong Kong today?\nOr: Briefly introduce Sereleia',
        'upload_files': '📎 Upload Files (Optional)',
        'upload_pdf': 'Upload PDF Document',
        'pdf_help': 'Supports PDF format documents',
        'upload_image': 'Upload Image',
        'image_help': 'Supports PNG, JPG, JPEG, GIF, WEBP formats',
        'uploaded': '✅ Uploaded',
        'current_pdf': '📄 Current PDF',
        'current_image': '🖼️ Current Image',
        'remove_pdf': '🗑️ Remove PDF',
        'remove_image': '🗑️ Remove Image',
        'image_preview': 'Image Preview',
        'submit': '🚀 Submit Question',
        'current_status': '📊 Current Status',
        'no_pdf': '📄 No PDF uploaded',
        'no_image': '🖼️ No image uploaded',
        'conversation_count': 'Conversation Rounds',
        'thinking': '🤔 Thinking, please wait...',
        'processing_pdf': '📄 Processing PDF',
        'processing_image': '🖼️ Processing image',
        'answer': '💡 Answer',
        'file_not_found': '❌ File not found',
        'file_not_found_hint': '💡 Tip: Please ensure the file has been uploaded correctly',
        'openai_key_error': '❌ Image analysis requires OPENAI_API_KEY configuration',
        'openai_key_hint': '💡 Tip: Image analysis is optional, you can continue using text and PDF features',
        'pypdf2_error': '❌ PDF processing requires PyPDF2 installation',
        'pypdf2_hint': '💡 Tip: Please run pip install PyPDF2',
        'runtime_error': '❌ Runtime error',
        'general_error': '❌ Error processing question',
        'error_hint': '💡 Tip: Please check API key configuration and network connection',
        'view_error': 'View detailed error information',
        'no_question': '⚠️ Please enter a question before submitting',
        'chat_history': '📜 Conversation History',
        'question_label': 'Question',
        'answer_label': 'Answer',
        'footer_line1': 'Askπ - Intelligent Q&A System | Powered by RAG Technology',
        'footer_line2': 'Multimodal Input | Real-time Information Retrieval | Local Knowledge Base'
    }
}

# 初始化語言選擇
if 'language' not in st.session_state:
    st.session_state.language = 'zh-HK'  # 默認繁體中文

def get_text(key):
    """獲取當前語言的文本"""
    return TEXTS[st.session_state.language].get(key, key)

# 自定义CSS样式
st.markdown("""
    <style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        text-align: center;
        color: #666;
        font-size: 1.2rem;
        margin-bottom: 2rem;
    }
    .stButton>button {
        width: 100%;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        font-weight: bold;
        border: none;
        border-radius: 10px;
        padding: 0.75rem;
        font-size: 1.1rem;
    }
    .stButton>button:hover {
        background: linear-gradient(90deg, #764ba2 0%, #667eea 100%);
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.2);
    }
    .answer-box {
        background: #f8f9fa;
        border-left: 4px solid #667eea;
        padding: 1.5rem;
        border-radius: 10px;
        margin-top: 1rem;
    }
    .upload-section {
        background: #ffffff;
        border: 2px dashed #667eea;
        border-radius: 10px;
        padding: 2rem;
        text-align: center;
        margin: 1rem 0;
    }
    </style>
""", unsafe_allow_html=True)

# 初始化session state
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'uploaded_pdf' not in st.session_state:
    st.session_state.uploaded_pdf = None
if 'uploaded_image' not in st.session_state:
    st.session_state.uploaded_image = None

# 標題
st.markdown(f'<h1 class="main-header">{get_text("title")}</h1>', unsafe_allow_html=True)
st.markdown(f'<p class="sub-header">{get_text("subtitle")}</p>', unsafe_allow_html=True)

# 側邊欄
with st.sidebar:
    # 語言選擇器
    st.header("🌐 Language / 語言")
    language_options = {
        '繁體中文': 'zh-HK',
        'English': 'en'
    }
    selected_lang = st.radio(
        "選擇語言 / Select Language",
        options=list(language_options.keys()),
        index=0 if st.session_state.language == 'zh-HK' else 1,
        key="lang_selector"
    )
    st.session_state.language = language_options[selected_lang]
    
    st.divider()
    
    st.header(get_text('sidebar_title'))
    st.markdown(get_text('sidebar_content'))
    
    st.divider()
    
    st.header(get_text('settings'))
    show_history = st.checkbox(get_text('show_history'), value=True)
    if st.button(get_text('clear_history')):
        st.session_state.chat_history = []
        st.session_state.uploaded_pdf = None
        st.session_state.uploaded_image = None
        st.rerun()

# 主界面布局
col1, col2 = st.columns([2, 1])

with col1:
    st.header(get_text('input_question'))
    
    # 問題輸入框
    user_question = st.text_area(
        get_text('question_placeholder'),
        height=100,
        placeholder=get_text('question_hint'),
        key="question_input"
    )
    
    # 上傳檔案區域
    st.markdown('<div class="upload-section">', unsafe_allow_html=True)
    st.subheader(get_text('upload_files'))
    
    col_upload1, col_upload2 = st.columns(2)
    
    with col_upload1:
        uploaded_pdf = st.file_uploader(
            get_text('upload_pdf'),
            type=['pdf'],
            key="pdf_uploader",
            help=get_text('pdf_help')
        )
        if uploaded_pdf is not None:
            st.session_state.uploaded_pdf = uploaded_pdf
            st.success(f"{get_text('uploaded')}: {uploaded_pdf.name} ({uploaded_pdf.size / 1024:.1f} KB)")
        elif st.session_state.uploaded_pdf is not None:
            st.info(f"{get_text('current_pdf')}: {st.session_state.uploaded_pdf.name}")
            if st.button(get_text('remove_pdf'), key="remove_pdf"):
                st.session_state.uploaded_pdf = None
                st.rerun()
    
    with col_upload2:
        uploaded_image = st.file_uploader(
            get_text('upload_image'),
            type=['png', 'jpg', 'jpeg', 'gif', 'webp'],
            key="image_uploader",
            help=get_text('image_help')
        )
        if uploaded_image is not None:
            st.session_state.uploaded_image = uploaded_image
            st.success(f"{get_text('uploaded')}: {uploaded_image.name} ({uploaded_image.size / 1024:.1f} KB)")
            # 顯示圖片預覽
            st.image(uploaded_image, caption=get_text('image_preview'), width='stretch')
        elif st.session_state.uploaded_image is not None:
            st.info(f"{get_text('current_image')}: {st.session_state.uploaded_image.name}")
            if st.button(get_text('remove_image'), key="remove_image"):
                st.session_state.uploaded_image = None
                st.rerun()
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # 提交按鈕
    submit_button = st.button(get_text('submit'), type="primary")

with col2:
    st.header(get_text('current_status'))
    
    # 顯示上傳的檔案
    if st.session_state.uploaded_pdf:
        st.info(f"📄 PDF: {st.session_state.uploaded_pdf.name}")
    else:
        st.info(get_text('no_pdf'))
    
    if st.session_state.uploaded_image:
        st.info(f"🖼️ {get_text('current_image')}: {st.session_state.uploaded_image.name}")
    else:
        st.info(get_text('no_image'))
    
    st.divider()
    
    # 顯示對話歷史數量
    st.metric(get_text('conversation_count'), len(st.session_state.chat_history))

# 處理提交
if submit_button and user_question:
    with st.spinner(get_text('thinking')):
        try:
            # 保存上傳的檔案到臨時目錄
            pdf_path = None
            image_path = None
            
            if st.session_state.uploaded_pdf:
                # 重置檔案指針並創建臨時檔案保存PDF
                st.session_state.uploaded_pdf.seek(0)
                with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_pdf:
                    tmp_pdf.write(st.session_state.uploaded_pdf.read())
                    pdf_path = tmp_pdf.name
                st.session_state.uploaded_pdf.seek(0)  # 重置以便下次使用
            
            if st.session_state.uploaded_image:
                # 重置檔案指針並創建臨時檔案保存圖片
                st.session_state.uploaded_image.seek(0)
                file_ext = Path(st.session_state.uploaded_image.name).suffix
                with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_img:
                    tmp_img.write(st.session_state.uploaded_image.read())
                    image_path = tmp_img.name
                st.session_state.uploaded_image.seek(0)  # 重置以便下次使用
            
            # 顯示處理資訊
            if pdf_path:
                st.info(f"{get_text('processing_pdf')}: {os.path.basename(pdf_path)}")
            if image_path:
                st.info(f"{get_text('processing_image')}: {os.path.basename(image_path)}")
            
            # 調用RAG系統
            answer = rag_answer(
                user_question=user_question,
                pdf_path=pdf_path,
                image_path=image_path
            )
            
            # 清理臨時檔案
            if pdf_path and os.path.exists(pdf_path):
                os.unlink(pdf_path)
            if image_path and os.path.exists(image_path):
                os.unlink(image_path)
            
            # 保存到對話歷史
            st.session_state.chat_history.append({
                "question": user_question,
                "answer": answer,
                "has_pdf": pdf_path is not None,
                "has_image": image_path is not None
            })
            
            # 顯示回答
            st.markdown('<div class="answer-box">', unsafe_allow_html=True)
            st.markdown(f"### {get_text('answer')}")
            st.markdown(answer)
            st.markdown('</div>', unsafe_allow_html=True)
            
        except FileNotFoundError as e:
            logger.error(f"File not found: {e}", exc_info=True)
            st.error(f"{get_text('file_not_found')}: {str(e)}")
            st.info(get_text('file_not_found_hint'))
        except RuntimeError as e:
            logger.error(f"Runtime error: {e}", exc_info=True)
            error_msg = str(e)
            if "OPENAI_API_KEY" in error_msg:
                st.error(get_text('openai_key_error'))
                st.info(get_text('openai_key_hint'))
            elif "PyPDF2" in error_msg:
                st.error(get_text('pypdf2_error'))
                st.info(get_text('pypdf2_hint'))
            else:
                st.error(f"{get_text('runtime_error')}: {error_msg}")
        except Exception as e:
            logger.error(f"Error in RAG system: {e}", exc_info=True)
            st.error(f"{get_text('general_error')}: {str(e)}")
            st.info(get_text('error_hint'))
            import traceback
            with st.expander(get_text('view_error')):
                st.code(traceback.format_exc())

elif submit_button and not user_question:
    st.warning(get_text('no_question'))

# 顯示對話歷史
if show_history and st.session_state.chat_history:
    st.divider()
    st.header(get_text('chat_history'))
    
    for i, chat in enumerate(reversed(st.session_state.chat_history[-10:])):  # 只顯示最近10條
        with st.expander(f"{get_text('question_label')} {len(st.session_state.chat_history) - i}: {chat['question'][:50]}..."):
            if chat['has_pdf']:
                st.markdown("📄 **PDF文檔**" if st.session_state.language == 'zh-HK' else "📄 **PDF Document**")
            if chat['has_image']:
                st.markdown("🖼️ **圖片**" if st.session_state.language == 'zh-HK' else "🖼️ **Image**")
            st.markdown(f"**{get_text('question_label')}：**" if st.session_state.language == 'zh-HK' else f"**{get_text('question_label')}:**")
            st.markdown(chat['question'])
            st.markdown(f"**{get_text('answer_label')}：**" if st.session_state.language == 'zh-HK' else f"**{get_text('answer_label')}:**")
            st.markdown(chat['answer'])

# 頁腳
st.divider()
st.markdown(
    f"""
    <div style='text-align: center; color: #666; padding: 2rem;'>
        <p>{get_text('footer_line1')}</p>
        <p>{get_text('footer_line2')}</p>
    </div>
    """,
    unsafe_allow_html=True
)


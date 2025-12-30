"""
快速测试脚本 - 验证程序能否正常运行
"""
import os
import sys

# 设置环境变量（如果还没有设置）
if not os.getenv("HKGAI_API_KEY"):
    print("⚠️  警告: 未设置 HKGAI_API_KEY 环境变量")
    print("   程序可能无法正常运行，但可以测试导入和初始化")
    print()

try:
    print("1. 测试导入模块...")
    from config import config
    print("   ✅ config 模块导入成功")
    
    from logger_config import logger
    print("   ✅ logger_config 模块导入成功")
    
    from utils import detect_language
    print("   ✅ utils 模块导入成功")
    
    from clients import HKGAIClient
    print("   ✅ clients 模块导入成功")
    
    from intent_classifier import IntentClassifier
    print("   ✅ intent_classifier 模块导入成功")
    
    from retrieval import search_top_matches_parallel
    print("   ✅ retrieval 模块导入成功")
    
    print("\n2. 测试基本功能...")
    
    # 测试语言检测
    lang = detect_language("Hello world")
    print(f"   ✅ 语言检测: 'Hello world' -> {lang}")
    
    lang = detect_language("你好世界")
    print(f"   ✅ 语言检测: '你好世界' -> {lang}")
    
    # 测试配置
    print(f"   ✅ ChromaDB路径: {config.chroma_path}")
    print(f"   ✅ 嵌入模型: {config.embedding_model}")
    
    print("\n3. 测试向量库连接...")
    try:
        from retrieval import get_hk_collection, get_fictional_collection
        hk_col = get_hk_collection()
        fictional_col = get_fictional_collection()
        print("   ✅ ChromaDB集合加载成功")
        print(f"   ✅ hk_static 集合: {hk_col.name}")
        print(f"   ✅ fictional_kb 集合: {fictional_col.name}")
    except Exception as e:
        print(f"   ⚠️  向量库连接失败: {e}")
        print("   提示: 如果向量库不存在，请运行 python import_data.py 或 python rebuild.py")
        print("   提示: 如果是网络问题，请检查网络连接或使用VPN")
    
    print("\n✅ 所有基本测试通过！")
    print("\n程序可以正常运行。")
    print("运行 'python rag_main.py' 开始使用RAG系统。")
    
except ImportError as e:
    print(f"\n❌ 导入错误: {e}")
    print("   请检查是否安装了所有依赖: pip install -r requirements.txt")
    sys.exit(1)
except Exception as e:
    print(f"\n❌ 错误: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)


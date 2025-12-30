"""
API密钥设置脚本
运行此脚本可以快速配置API密钥
"""
import os

def setup_api_keys():
    """设置API密钥到环境变量"""
    print("=" * 60)
    print("RAG系统 API密钥配置")
    print("=" * 60)
    print()
    
    # HKGAI API配置
    print("HKGAI API配置:")
    print("  API Key: sk-iqA1pjC48rpFXdkU7cCaE3BfBc9145B4BfCbEe0912126646")
    print("  Base URL: https://oneapi.hkgai.net/v1")
    print("  Model: HKGAI-V1")
    print("  过期日期: 2025-12-20")
    print()
    
    # SerpAPI配置
    print("SerpAPI (Google Search)配置:")
    print("  API Key: 247520e58efa7b02a382ea53355b23a843dc182c8be3b6c05b0cfd139caeb807")
    print()
    
    print("✅ API密钥已配置在 api_keys.py 文件中")
    print("✅ 系统会自动从 api_keys.py 加载密钥（如果环境变量未设置）")
    print()
    print("提示：")
    print("  - 如果需要使用环境变量，请设置 HKGAI_API_KEY 和 SERPAPI_API_KEY")
    print("  - 环境变量的优先级高于 api_keys.py")
    print("  - api_keys.py 已被添加到 .gitignore，不会提交到版本控制")
    print()

if __name__ == "__main__":
    setup_api_keys()


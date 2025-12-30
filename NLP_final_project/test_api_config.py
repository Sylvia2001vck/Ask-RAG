"""
测试API配置是否正确加载
"""
import sys

def test_api_config():
    """测试API配置"""
    print("测试API配置加载...")
    print("=" * 60)
    
    try:
        from config import config
        
        # 测试HKGAI配置
        print("\n1. HKGAI API配置:")
        if config.hkgai_api_key:
            print(f"   ✅ API Key: {config.hkgai_api_key[:20]}...{config.hkgai_api_key[-10:]}")
        else:
            print("   ❌ API Key: 未设置")
            return False
        
        print(f"   ✅ Base URL: {config.hkgai_base_url}")
        print(f"   ✅ Model: {config.hkgai_model}")
        
        # 测试SerpAPI配置
        print("\n2. SerpAPI配置:")
        if config.serpapi_api_key:
            print(f"   ✅ API Key: {config.serpapi_api_key[:20]}...{config.serpapi_api_key[-10:]}")
        else:
            print("   ⚠️  API Key: 未设置（Google搜索功能将不可用）")
        
        # 测试配置验证
        print("\n3. 配置验证:")
        try:
            config.validate()
            print("   ✅ 配置验证通过")
        except ValueError as e:
            print(f"   ❌ 配置验证失败: {e}")
            return False
        
        # 测试客户端初始化
        print("\n4. 客户端初始化测试:")
        try:
            from clients import HKGAIClient
            client = HKGAIClient()
            print("   ✅ HKGAI客户端初始化成功")
        except Exception as e:
            print(f"   ❌ HKGAI客户端初始化失败: {e}")
            return False
        
        if config.serpapi_api_key:
            try:
                from clients import GoogleSearchClient
                search_client = GoogleSearchClient()
                print("   ✅ GoogleSearch客户端初始化成功")
            except Exception as e:
                print(f"   ⚠️  GoogleSearch客户端初始化失败: {e}")
        
        print("\n" + "=" * 60)
        print("✅ 所有配置测试通过！")
        print("=" * 60)
        return True
        
    except ImportError as e:
        print(f"\n❌ 导入错误: {e}")
        print("   请确保已安装所有依赖: pip install -r requirements.txt")
        return False
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_api_config()
    sys.exit(0 if success else 1)


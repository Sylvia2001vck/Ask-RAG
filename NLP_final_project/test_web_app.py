"""
测试Askπ网页版功能
"""
import requests
import time
import sys

def test_web_app(port=8501, timeout=30):
    """测试网页应用是否正常运行"""
    url = f"http://localhost:{port}"
    
    print("=" * 60)
    print("Askπ 网页版功能测试")
    print("=" * 60)
    print()
    
    print(f"🔍 检查服务器状态...")
    print(f"   访问地址: {url}")
    
    # 等待服务器启动
    print("   等待服务器启动...")
    max_attempts = timeout
    for i in range(max_attempts):
        try:
            response = requests.get(url, timeout=2)
            if response.status_code == 200:
                print(f"   ✅ 服务器运行正常！")
                print(f"   ✅ HTTP状态码: {response.status_code}")
                print(f"   ✅ 响应时间: {i+1}秒")
                break
        except requests.exceptions.ConnectionError:
            if i < max_attempts - 1:
                time.sleep(1)
                print(f"   ⏳ 等待中... ({i+1}/{max_attempts})", end='\r')
            else:
                print(f"\n   ❌ 无法连接到服务器")
                print(f"   💡 请确保已启动应用: python run_web.py")
                return False
        except Exception as e:
            print(f"\n   ❌ 连接错误: {e}")
            return False
    else:
        print(f"\n   ❌ 服务器启动超时")
        return False
    
    print()
    print("=" * 60)
    print("✅ 测试通过！")
    print("=" * 60)
    print()
    print(f"📱 请在浏览器中访问: {url}")
    print()
    print("测试项目:")
    print("  ✅ 服务器启动")
    print("  ✅ HTTP响应正常")
    print("  ⏳ 请在浏览器中测试以下功能:")
    print("     - 文本问答")
    print("     - PDF上传")
    print("     - 图片上传")
    print("     - 对话历史")
    print()
    
    return True

if __name__ == "__main__":
    port = 8501
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except:
            pass
    
    success = test_web_app(port)
    sys.exit(0 if success else 1)


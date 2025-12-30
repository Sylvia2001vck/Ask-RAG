"""
启动Askπ网页版 - 增强版（带错误检查和提示）
"""
import subprocess
import sys
import os

def check_dependencies():
    """检查必要的依赖"""
    print("🔍 检查依赖...")
    missing = []
    
    try:
        import streamlit
        print("   ✅ streamlit 已安装")
    except ImportError:
        print("   ❌ streamlit 未安装")
        missing.append("streamlit")
    
    try:
        import requests
        print("   ✅ requests 已安装")
    except ImportError:
        print("   ❌ requests 未安装")
        missing.append("requests")
    
    try:
        from rag_main import rag_answer
        print("   ✅ RAG模块 导入成功")
    except ImportError as e:
        print(f"   ❌ RAG模块 导入失败: {e}")
        print("   💡 提示: 请检查是否安装了所有依赖: pip install -r requirements.txt")
        return False
    
    if missing:
        print(f"\n❌ 缺少依赖: {', '.join(missing)}")
        print(f"💡 请运行: pip install {' '.join(missing)}")
        return False
    
    return True

def check_api_keys():
    """检查API密钥配置"""
    print("\n🔑 检查API密钥配置...")
    
    try:
        from config import config
        
        if config.hkgai_api_key:
            print("   ✅ HKGAI_API_KEY 已配置")
        else:
            print("   ⚠️  HKGAI_API_KEY 未配置（必需）")
            print("   💡 提示: 请在 api_keys.py 中设置或设置环境变量")
        
        if config.serpapi_api_key:
            print("   ✅ SERPAPI_API_KEY 已配置（可选）")
        else:
            print("   ⚠️  SERPAPI_API_KEY 未配置（可选，用于实时信息搜索）")
        
        if config.openai_api_key:
            print("   ✅ OPENAI_API_KEY 已配置（可选）")
        else:
            print("   ⚠️  OPENAI_API_KEY 未配置（可选，用于图片分析）")
        
        if not config.hkgai_api_key:
            print("\n⚠️  警告: HKGAI_API_KEY 未配置，系统可能无法正常工作")
            response = input("   是否继续启动？(y/n): ")
            if response.lower() != 'y':
                return False
        
        return True
    except Exception as e:
        print(f"   ⚠️  配置检查失败: {e}")
        print("   💡 提示: 系统将尝试继续启动")
        return True

def find_available_port(start_port=8501, max_attempts=10):
    """查找可用端口"""
    import socket
    for i in range(max_attempts):
        port = start_port + i
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        result = sock.connect_ex(('127.0.0.1', port))
        sock.close()
        if result != 0:  # 端口可用
            return port
    return None

def check_port(port=8501):
    """检查端口是否被占用"""
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex(('127.0.0.1', port))
    sock.close()
    return result != 0

def kill_port_process(port):
    """尝试关闭占用端口的进程（Windows）"""
    try:
        import subprocess
        # 查找占用端口的进程
        result = subprocess.run(
            ['netstat', '-ano'], 
            capture_output=True, 
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
        )
        for line in result.stdout.split('\n'):
            if f':{port}' in line and 'LISTENING' in line:
                parts = line.split()
                if len(parts) > 4:
                    pid = parts[-1]
                    try:
                        subprocess.run(
                            ['taskkill', '/F', '/PID', pid],
                            capture_output=True,
                            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
                        )
                        return True
                    except:
                        pass
    except:
        pass
    return False

def main():
    """启动Streamlit应用"""
    print("=" * 70)
    print(" " * 15 + "Askπ - 智能问答系统网页版")
    print("=" * 70)
    print()
    
    # 检查依赖
    if not check_dependencies():
        print("\n❌ 依赖检查失败，请先安装缺失的依赖")
        sys.exit(1)
    
    # 检查API密钥
    if not check_api_keys():
        print("\n❌ API密钥检查失败")
        sys.exit(1)
    
    # 查找可用端口
    preferred_port = 8501
    port = find_available_port(preferred_port)
    
    if port is None:
        print(f"\n❌ 错误: 无法找到可用端口（尝试了 {preferred_port}-{preferred_port+9}）")
        sys.exit(1)
    
    if port != preferred_port:
        print(f"\n⚠️  端口 {preferred_port} 已被占用")
        print(f"💡 自动切换到端口 {port}")
        
        # 询问是否尝试关闭占用端口的进程
        if sys.platform == 'win32':
            response = input(f"   是否尝试关闭占用端口 {preferred_port} 的进程？(y/n): ")
            if response.lower() == 'y':
                if kill_port_process(preferred_port):
                    print(f"   ✅ 已关闭占用端口 {preferred_port} 的进程")
                    # 等待一下让端口释放
                    import time
                    time.sleep(1)
                    if check_port(preferred_port):
                        port = preferred_port
                        print(f"   ✅ 现在使用端口 {port}")
                    else:
                        print(f"   ⚠️  端口 {preferred_port} 仍被占用，使用端口 {port}")
                else:
                    print(f"   ⚠️  无法关闭占用端口的进程，使用端口 {port}")
    
    print("\n" + "=" * 70)
    print("🚀 正在启动Web服务器...")
    print("=" * 70)
    print()
    print(f"📱 浏览器将自动打开 http://localhost:{port}")
    print("🛑 按 Ctrl+C 停止服务器")
    print()
    print("=" * 70)
    print()
    
    # 启动streamlit应用
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "app.py",
            "--server.port", str(port),
            "--server.headless", "false",
            "--browser.gatherUsageStats", "false"
        ])
    except KeyboardInterrupt:
        print("\n\n✅ 服务器已停止")
    except FileNotFoundError:
        print("\n❌ 错误: 找不到 streamlit 命令")
        print("💡 请确保已安装 streamlit: pip install streamlit")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 启动失败: {e}")
        print("\n💡 常见问题解决方案:")
        print("   1. 检查是否安装了所有依赖: pip install -r requirements.txt")
        print("   2. 检查API密钥配置: 查看 api_keys.py 或设置环境变量")
        print("   3. 检查端口是否被占用: 尝试使用其他端口")
        print("   4. 查看详细错误日志: rag_system.log")
        import traceback
        print("\n详细错误信息:")
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 再见！")
        sys.exit(0)


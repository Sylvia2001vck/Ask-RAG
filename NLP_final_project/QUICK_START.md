# 快速启动指南

## ✅ API密钥已配置

所有API密钥已配置在 `api_keys.py` 文件中，**无需额外配置即可使用**。

### 已配置的API密钥

1. **HKGAI API**
   - API Key: `sk-iqA1pjC48rpFXdkU7cCaE3BfBc9145B4BfCbEe0912126646`
   - Base URL: `https://oneapi.hkgai.net/v1`
   - Model: `HKGAI-V1`
   - 过期日期: `2025-12-20`

2. **SerpAPI (Google Search)**
   - API Key: `247520e58efa7b02a382ea53355b23a843dc182c8be3b6c05b0cfd139caeb807`

## 🚀 快速开始

### 1. 验证配置

运行配置测试脚本：

```bash
python test_api_config.py
```

如果看到以下输出，说明配置成功：
```
✅ HKGAI API配置正确
✅ SerpAPI配置正确
✅ 客户端初始化成功
```

### 2. 运行程序

```bash
python rag_main.py
```

### 3. 使用示例

程序启动后，按照提示输入：

1. **输入问题**：例如 "香港的历史是什么？"
2. **输入PDF路径**（可选）：直接回车跳过
3. **输入图片路径**（可选）：直接回车跳过
4. **查看回答**

## 📝 配置说明

### 优先级顺序

1. **环境变量**（最高优先级）
2. **api_keys.py**（默认值）
3. **错误**（如果都未设置）

### 使用环境变量（可选）

如果需要使用自己的API密钥：

**Windows (PowerShell)**
```powershell
$env:HKGAI_API_KEY="your_key"
$env:SERPAPI_API_KEY="your_key"
```

**Linux/Mac**
```bash
export HKGAI_API_KEY="your_key"
export SERPAPI_API_KEY="your_key"
```

## 🔧 故障排除

### 问题：配置测试失败

**解决方案**：
1. 检查 `api_keys.py` 文件是否存在
2. 运行 `python test_api_config.py` 查看详细错误
3. 检查网络连接

### 问题：API调用失败

**解决方案**：
1. 检查API密钥是否有效
2. 检查网络连接
3. 检查API密钥是否过期（HKGAI API有效期至2025-12-20）
4. 查看日志文件 `rag_system.log`

## 📚 相关文件

- `api_keys.py`: API密钥配置文件（包含默认密钥）
- `config.py`: 配置管理模块
- `clients.py`: API客户端
- `test_api_config.py`: 配置测试脚本
- `API_KEYS_INFO.md`: API密钥详细说明
- `.gitignore`: Git忽略文件（包含 `api_keys.py`）

## 🎯 下一步

1. 运行 `python rag_main.py` 开始使用RAG系统
2. 查看 `README.md` 了解详细功能
3. 查看 `API_KEYS_INFO.md` 了解API密钥配置详情

---

**注意**：`api_keys.py` 已添加到 `.gitignore`，不会提交到版本控制系统。


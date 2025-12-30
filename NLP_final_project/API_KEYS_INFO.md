# API密钥配置说明

## 已配置的API密钥

### HKGAI API
- **API Key**: `sk-iqA1pjC48rpFXdkU7cCaE3BfBc9145B4BfCbEe0912126646`
- **Base URL**: `https://oneapi.hkgai.net/v1`
- **Model ID**: `HKGAI-V1`
- **过期日期**: `2025-12-20`

### SerpAPI (Google Search)
- **API Key**: `247520e58efa7b02a382ea53355b23a843dc182c8be3b6c05b0cfd139caeb807`

## 配置方式

### 方式一：使用默认配置（推荐）

项目已包含 `api_keys.py` 文件，其中配置了上述API密钥。系统会自动加载这些密钥，**无需任何额外配置即可使用**。

### 方式二：使用环境变量

如果需要使用自己的API密钥，可以通过环境变量设置：

**Windows (PowerShell)**
```powershell
$env:HKGAI_API_KEY="your_api_key"
$env:SERPAPI_API_KEY="your_api_key"
```

**Linux/Mac**
```bash
export HKGAI_API_KEY="your_api_key"
export SERPAPI_API_KEY="your_api_key"
```

**注意**：环境变量的优先级高于 `api_keys.py` 中的默认值。

## 验证配置

运行以下命令验证API配置是否正确：

```bash
python test_api_config.py
```

如果配置正确，会显示：
- ✅ HKGAI API配置正确
- ✅ SerpAPI配置正确
- ✅ 客户端初始化成功

## 安全说明

1. **`api_keys.py` 已添加到 `.gitignore`**
   - 该文件不会被提交到版本控制系统
   - 包含敏感信息，请勿分享

2. **环境变量优先级**
   - 如果设置了环境变量，系统会优先使用环境变量
   - 如果未设置环境变量，系统会使用 `api_keys.py` 中的默认值

3. **密钥管理建议**
   - 生产环境建议使用环境变量
   - 不要将API密钥提交到版本控制系统
   - 定期更换API密钥

## 故障排除

### 问题：API密钥未加载

**解决方案**：
1. 检查 `api_keys.py` 文件是否存在
2. 检查环境变量是否设置正确
3. 运行 `python test_api_config.py` 查看详细错误信息

### 问题：API调用失败

**解决方案**：
1. 检查API密钥是否有效
2. 检查网络连接
3. 检查API密钥是否过期（HKGAI API密钥有效期至2025-12-20）
4. 查看日志文件 `rag_system.log` 获取详细错误信息

## 相关文件

- `api_keys.py`: API密钥配置文件（包含默认密钥）
- `config.py`: 配置管理模块（加载API密钥）
- `clients.py`: API客户端（使用配置的密钥）
- `test_api_config.py`: API配置测试脚本
- `.gitignore`: Git忽略文件（包含 `api_keys.py`）


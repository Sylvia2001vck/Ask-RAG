# RAG智能问答系统

一个功能完整的检索增强生成（RAG）系统，支持多模态输入、双语识别、意图分类和智能数据源选择。

## 📋 目录

- [功能特性](#功能特性)
- [系统架构](#系统架构)
- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [使用方法](#使用方法)
- [模块说明](#模块说明)
- [示例](#示例)
- [故障排除](#故障排除)
- [开发说明](#开发说明)

## ✨ 功能特性

### 核心功能

1. **双语识别**
   - 自动检测输入语言（中文/英文）
   - 根据输入语言自动调整输出语言
   - 支持中英文混合输入

2. **意图分类**
   - 自动识别4类用户意图：
     - `factual_query`: 事实查询（从知识库检索）
     - `realtime_info`: 实时信息（需要联网搜索）
     - `fictional_content`: 虚构内容（从虚构知识库检索）
     - `general_chat`: 一般对话

3. **智能数据源选择**
   - 根据意图自动选择合适的数据源
   - 支持多数据源并行检索
   - 动态调整检索策略

4. **多模态支持**
   - **文本检索**: 从本地向量库检索相关信息
   - **PDF文档**: 支持PDF文件内容提取和分析
   - **图片理解**: 使用OpenAI Vision API分析图片内容
   - **实时搜索**: 集成Google Search API获取最新信息

5. **高级检索**
   - **并行检索**: 多数据源并行查询，提升速度
   - **BM25重排序**: 结合向量相似度和BM25算法优化结果
   - **差异化规则**: 针对不同内容类型采用不同的排序策略

6. **结果优化**
   - 虚构内容来源标注
   - 语言适配的输出
   - 多数据源结果融合

### 技术特性

- ✅ **模块化设计**: 代码结构清晰，易于维护和扩展
- ✅ **统一配置管理**: 通过环境变量统一管理配置
- ✅ **完善的日志系统**: 支持控制台和文件日志
- ✅ **缓存机制**: 自动缓存检索结果，提升性能
- ✅ **错误处理**: 完善的异常处理和错误提示
- ✅ **单元测试**: 提供完整的测试套件

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                    用户输入层                            │
│  (文本问题 + 可选PDF + 可选图片)                        │
└──────────────────┬──────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────┐
│                  语言检测模块                              │
│              (detect_language)                            │
└──────────────────┬──────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────┐
│                  意图分类模块                             │
│            (IntentClassifier)                            │
└──────────────────┬──────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────┐
│                数据源选择模块                             │
│           (select_data_sources)                          │
└──────────────────┬──────────────────────────────────────┘
                   │
        ┌──────────┴──────────┐
        │                     │
┌───────▼────────┐  ┌────────▼────────┐  ┌──────────────┐
│  本地向量检索   │  │   PDF解析       │  │  图片理解     │
│  (并行检索)    │  │  (extract_text) │  │  (Vision API) │
└───────┬────────┘  └────────────────┘  └──────────────┘
        │
┌───────▼──────────────────────────────────────────────────┐
│              BM25重排序 + 结果融合                        │
└───────┬──────────────────────────────────────────────────┘
        │
┌───────▼──────────────────────────────────────────────────┐
│              实时信息检索 (可选)                           │
│            (Google Search API)                            │
└───────┬──────────────────────────────────────────────────┘
        │
┌───────▼──────────────────────────────────────────────────┐
│              上下文构建 + 语言适配                          │
└───────┬──────────────────────────────────────────────────┘
        │
┌───────▼──────────────────────────────────────────────────┐
│              HKGAI模型生成回答                            │
└───────┬──────────────────────────────────────────────────┘
        │
┌───────▼──────────────────────────────────────────────────┐
│                  结果输出                                  │
│        (带来源标注的语言适配回答)                         │
└──────────────────────────────────────────────────────────┘
```

## 🚀 快速开始

### 环境要求

- Python 3.8+
- 8GB+ RAM（用于运行嵌入模型）
- 网络连接（用于API调用和模型下载）

### 安装步骤

1. **克隆或下载项目**
   ```bash
   cd NLP_final_project
   ```

2. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

3. **配置API密钥**
   
   **方式一：使用项目提供的默认密钥（推荐）**
   
   项目已包含默认API密钥配置在 `api_keys.py` 文件中：
   - HKGAI API Key: 已配置（有效期至 2025-12-20）
   - SerpAPI Key: 已配置（用于Google搜索）
   
   系统会自动从 `api_keys.py` 加载密钥，无需额外配置即可使用。
   
   **方式二：使用环境变量（可选）**
   
   如果需要使用自己的API密钥，可以设置环境变量：
   ```bash
   # Windows (PowerShell)
   $env:HKGAI_API_KEY="your_hkgai_api_key"
   $env:OPENAI_API_KEY="your_openai_api_key"  # 可选，用于图片理解
   $env:SERPAPI_API_KEY="your_serpapi_key"    # 可选，用于实时搜索
   
   # Linux/Mac
   export HKGAI_API_KEY="your_hkgai_api_key"
   export OPENAI_API_KEY="your_openai_api_key"
   export SERPAPI_API_KEY="your_serpapi_key"
   ```
   
   **注意**：环境变量的优先级高于 `api_keys.py` 中的默认值。
   
   **验证配置**：
   ```bash
   python test_api_config.py
   ```

4. **初始化向量库**（如果还没有）
   ```bash
   # 如果已有数据文件，运行导入脚本
   python import_data.py
   
   # 或使用重建脚本
   python rebuild.py
   ```

5. **运行系统**
   ```bash
   # 使用模块化版本（推荐）
   python rag_main.py
   
   # 或使用原始版本
   python RAG_online.py
   ```

## ⚙️ 配置说明

### API密钥配置

**默认配置（已提供）**
- HKGAI API密钥已在 `api_keys.py` 中配置
- SerpAPI密钥已在 `api_keys.py` 中配置
- 系统会自动加载，无需额外配置

**环境变量配置（可选）**
- `HKGAI_API_KEY`: HKGAI API密钥（如果未设置，使用 `api_keys.py` 中的默认值）
- `SERPAPI_API_KEY`: SerpAPI密钥（如果未设置，使用 `api_keys.py` 中的默认值）

### 可选配置

#### API密钥
- `OPENAI_API_KEY`: OpenAI API密钥（用于图片理解功能）
- `SERPAPI_API_KEY`: SerpAPI密钥（用于实时搜索功能）

#### ChromaDB配置
- `CHROMA_PATH`: 向量库存储路径（默认：`chroma_store`）
- `EMBEDDING_MODEL`: 嵌入模型名称（默认：`BAAI/bge-large-zh`）

#### HKGAI模型配置
- `HKGAI_BASE_URL`: API基础URL（默认：`https://oneapi.hkgai.net/v1`）
- `HKGAI_MODEL`: 模型名称（默认：`HKGAI-V1`）
- `HKGAI_MAX_TOKENS`: 最大token数（默认：`1000`）
- `HKGAI_TEMPERATURE`: 温度参数（默认：`0.7`）

#### 检索配置
- `DEFAULT_TOP_K`: 默认检索结果数量（默认：`5`）

#### PDF配置
- `PDF_MAX_CHARS`: PDF最大提取字符数（默认：`8000`）

#### 缓存配置
- `CACHE_ENABLED`: 是否启用缓存（默认：`true`）
- `CACHE_TTL`: 缓存过期时间/秒（默认：`3600`）
- `CACHE_MAX_SIZE`: 缓存最大条目数（默认：`1000`）

#### 日志配置
- `LOG_LEVEL`: 日志级别（默认：`INFO`，可选：`DEBUG`, `INFO`, `WARNING`, `ERROR`）
- `LOG_FILE`: 日志文件路径（默认：`rag_system.log`）

## 📖 使用方法

### 命令行交互模式

运行主程序后，按提示输入：

```bash
python rag_main.py
```

交互流程：
1. 输入问题
2. （可选）输入PDF文件路径
3. （可选）输入图片文件路径
4. 查看回答

### 编程接口

```python
from rag_main import rag_answer

# 基本使用
answer = rag_answer("香港的历史是什么？")
print(answer)

# 带PDF
answer = rag_answer(
    "这个PDF的主要内容是什么？",
    pdf_path="document.pdf"
)

# 带图片
answer = rag_answer(
    "这张图片里有什么？",
    image_path="image.jpg"
)

# 完整使用
answer = rag_answer(
    "根据PDF和图片，总结一下关键信息",
    pdf_path="document.pdf",
    image_path="image.jpg"
)
```

### 示例场景

#### 1. 事实查询
```python
# 系统会自动识别为 factual_query，从本地知识库检索
answer = rag_answer("香港的人口是多少？")
```

#### 2. 实时信息查询
```python
# 系统会自动识别为 realtime_info，使用Google搜索
answer = rag_answer("今天香港的天气怎么样？")
```

#### 3. 虚构内容查询
```python
# 系统会自动识别为 fictional_content，从虚构知识库检索
answer = rag_answer("哈利波特的故事是什么？")
```

#### 4. 多模态查询
```python
# 结合PDF和图片
answer = rag_answer(
    "根据这个文档和图片，分析一下市场趋势",
    pdf_path="market_report.pdf",
    image_path="chart.png"
)
```

## 📦 模块说明

### 核心模块

- **`config.py`**: 统一配置管理
  - 从环境变量加载配置
  - 配置验证
  - 默认值设置

- **`logger_config.py`**: 日志系统
  - 控制台和文件日志
  - 可配置日志级别
  - 详细的错误追踪

- **`cache.py`**: 缓存机制
  - 内存缓存
  - TTL支持
  - LRU淘汰策略
  - `@cached` 装饰器

### 功能模块

- **`clients.py`**: API客户端
  - `HKGAIClient`: HKGAI API客户端
  - `VisionClient`: OpenAI Vision客户端
  - `GoogleSearchClient`: Google搜索客户端

- **`utils.py`**: 工具函数
  - `detect_language()`: 语言检测
  - `extract_text_from_pdf()`: PDF文本提取

- **`retrieval.py`**: 检索模块
  - `search_top_matches_parallel()`: 并行检索
  - `rerank_with_bm25()`: BM25重排序
  - `build_local_context()`: 上下文构建

- **`intent_classifier.py`**: 意图分类
  - `IntentClassifier`: 意图分类器
  - `select_data_sources()`: 数据源选择

- **`rag_main.py`**: 主入口
  - `rag_answer()`: RAG主函数

### 数据文件

- **`hk_data.json`**: 香港本地知识库数据
- **`fictional_kb.json`**: 虚构知识库数据
- **`chroma_store/`**: ChromaDB向量库存储目录

### 工具脚本

- **`import_data.py`**: 数据导入脚本
- **`rebuild.py`**: 重建向量库脚本
- **`namespace_search.py`**: 命名空间搜索测试脚本

## 💡 示例

### 示例1: 简单问答

```python
from rag_main import rag_answer

question = "香港是什么时候回归的？"
answer = rag_answer(question)
print(answer)
```

**输出示例**:
```
香港于1997年7月1日回归中华人民共和国...

来源：本地知识库
```

### 示例2: 实时信息查询

```python
question = "今天香港的天气如何？"
answer = rag_answer(question)
print(answer)
```

**输出示例**:
```
根据最新信息，今天香港的天气...

来源：网络搜索；本地知识库
```

### 示例3: 多模态查询

```python
answer = rag_answer(
    "分析这个报告中的图表",
    pdf_path="report.pdf",
    image_path="chart.png"
)
print(answer)
```

**输出示例**:
```
根据PDF文档和图片分析，报告显示...

来源：PDF文档；用户图片；本地知识库
```

## 🔧 故障排除

### 常见问题

#### 1. API密钥错误
```
RuntimeError: 未找到环境变量 HKGAI_API_KEY，请先配置。
```
**解决方案**: 确保设置了正确的环境变量

#### 2. ChromaDB集合不存在
```
Collection not found: hk_static
```
**解决方案**: 运行 `python import_data.py` 或 `python rebuild.py` 初始化向量库

#### 3. 依赖包缺失
```
ModuleNotFoundError: No module named 'langdetect'
```
**解决方案**: 运行 `pip install -r requirements.txt` 安装所有依赖

#### 4. PDF提取失败
```
RuntimeError: 未安装 PyPDF2，请先运行: pip install PyPDF2
```
**解决方案**: 安装PyPDF2: `pip install PyPDF2`

#### 5. 图片理解失败
```
RuntimeError: 未设置 OPENAI_API_KEY 环境变量
```
**解决方案**: 设置OPENAI_API_KEY环境变量（如果不需要图片功能，可以不设置）

### 调试技巧

1. **启用详细日志**
   ```bash
   export LOG_LEVEL=DEBUG
   python rag_main.py
   ```

2. **查看日志文件**
   ```bash
   tail -f rag_system.log
   ```

3. **测试单个模块**
   ```python
   from utils import detect_language
   print(detect_language("Hello world"))  # 应该输出 'en'
   ```

## 🧪 测试

运行测试套件：

```bash
python test_rag_system.py
```

测试覆盖：
- 配置模块
- 语言检测
- 意图分类
- 缓存机制
- 检索模块
- API客户端（使用mock）

## 📝 开发说明

### 项目结构

```
NLP_final_project/
├── config.py                 # 配置管理
├── logger_config.py          # 日志配置
├── cache.py                  # 缓存机制
├── clients.py                # API客户端
├── utils.py                  # 工具函数
├── retrieval.py              # 检索模块
├── intent_classifier.py      # 意图分类
├── rag_main.py               # 主入口（推荐使用）
├── RAG_online.py             # 原始版本
├── RAG.py                    # 简化版本
├── test_rag_system.py        # 测试文件
├── import_data.py            # 数据导入
├── rebuild.py                # 重建向量库
├── namespace_search.py        # 搜索测试
├── requirements.txt          # 依赖列表
├── README.md                  # 本文档
├── IMPROVEMENTS.md           # 改进说明
├── hk_data.json              # 本地知识库数据
├── fictional_kb.json         # 虚构知识库数据
└── chroma_store/             # 向量库存储
```

### 扩展开发

#### 添加新的数据源

1. 在 `clients.py` 中添加新的客户端类
2. 在 `intent_classifier.py` 中更新数据源选择逻辑
3. 在 `rag_main.py` 中集成新数据源

#### 添加新的意图类型

1. 在 `intent_classifier.py` 中更新分类逻辑
2. 在 `select_data_sources()` 中添加新意图的数据源映射

#### 自定义检索策略

1. 修改 `retrieval.py` 中的检索函数
2. 调整BM25权重参数（在 `config.py` 中）

## 📄 许可证

本项目为学术项目，仅供学习和研究使用。

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📧 联系方式

如有问题，请通过Issue反馈。

---

**注意**: 使用本系统需要配置相应的API密钥。请妥善保管您的API密钥，不要将其提交到版本控制系统。


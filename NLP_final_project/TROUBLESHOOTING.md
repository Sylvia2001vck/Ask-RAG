# Askπ 故障排除指南

## 🚨 常见问题及解决方案

### 1. 启动失败 - 依赖问题

#### 问题：`ModuleNotFoundError: No module named 'streamlit'`
**解决方案：**
```bash
pip install streamlit
# 或安装所有依赖
pip install -r requirements.txt
```

#### 问题：`ModuleNotFoundError: No module named 'rag_main'`
**解决方案：**
- 确保在项目根目录运行
- 检查所有Python文件是否存在
- 运行 `pip install -r requirements.txt`

---

### 2. API密钥问题

#### 问题：`ValueError: HKGAI_API_KEY is required`
**解决方案：**
1. 检查 `api_keys.py` 文件是否存在且包含API密钥
2. 或设置环境变量：
   ```bash
   set HKGAI_API_KEY=your_key_here
   ```
3. 查看 `API_KEYS_INFO.md` 了解详细配置方法

---

### 3. 端口占用问题

#### 问题：`Address already in use` 或端口被占用
**解决方案：**
1. **方法1：使用其他端口**
   ```bash
   streamlit run app.py --server.port 8502
   ```

2. **方法2：关闭占用端口的程序**
   ```bash
   # Windows
   netstat -ano | findstr :8501
   taskkill /PID <进程ID> /F
   ```

---

### 4. 网络连接问题

#### 问题：无法连接HuggingFace下载模型
**症状：**
- 看到 "We couldn't connect to 'https://huggingface.co'"
- 向量库不可用警告

**解决方案：**
1. **检查网络连接**
   - 确保能访问互联网
   - 可能需要VPN（某些地区）

2. **使用离线模式**（如果模型已下载）
   - 模型会缓存在本地
   - 系统会自动降级到在线搜索模式

3. **继续使用**
   - 系统设计为优雅降级
   - 即使向量库不可用，仍可使用在线搜索功能

---

### 5. 文件上传问题

#### 问题：PDF或图片上传失败
**解决方案：**
1. **检查文件大小**
   - 建议小于10MB
   - 大文件可能导致超时

2. **检查文件格式**
   - PDF: 必须是有效的PDF文件
   - 图片: 支持 PNG, JPG, JPEG, GIF, WEBP

3. **检查文件权限**
   - 确保文件未被其他程序占用
   - 确保有读取权限

---

### 6. 回答生成慢或超时

#### 问题：等待时间过长
**可能原因：**
1. **首次运行**
   - 需要下载模型（可能很慢）
   - 后续运行会使用缓存

2. **网络问题**
   - API调用延迟
   - 网络不稳定

3. **复杂查询**
   - 需要检索多个数据源
   - 需要调用多个API

**解决方案：**
- 耐心等待（首次运行可能需要几分钟）
- 检查网络连接
- 查看日志文件 `rag_system.log` 了解详细进度

---

### 7. 浏览器无法打开

#### 问题：启动后浏览器没有自动打开
**解决方案：**
1. **手动打开浏览器**
   - 访问 `http://localhost:8501`
   - 或查看终端显示的URL

2. **检查防火墙**
   - 确保防火墙允许Python访问网络
   - 确保8501端口未被阻止

---

### 8. 导入错误

#### 问题：各种 `ImportError`
**解决方案：**
```bash
# 1. 确保在项目根目录
cd D:\HKUST学习资料\NLP\NLP_final_project(1)\NLP_final_project

# 2. 安装所有依赖
pip install -r requirements.txt

# 3. 检查Python版本（需要3.7+）
python --version
```

---

### 9. 权限问题

#### 问题：`PermissionError` 或文件访问被拒绝
**解决方案：**
1. **Windows**
   - 以管理员身份运行
   - 检查文件/文件夹权限

2. **临时文件**
   - 确保有写入临时目录的权限
   - 检查磁盘空间

---

### 10. 内存不足

#### 问题：`MemoryError` 或系统变慢
**解决方案：**
1. **关闭其他程序**
   - 释放内存
   - 特别是其他Python程序

2. **减少并发**
   - 不要同时运行多个实例
   - 关闭不必要的浏览器标签

---

## 🔍 调试技巧

### 1. 查看日志
```bash
# 查看日志文件
type rag_system.log
# 或
notepad rag_system.log
```

### 2. 启用详细输出
在 `app.py` 或 `rag_main.py` 中修改日志级别：
```python
# logger_config.py
logger.setLevel(logging.DEBUG)
```

### 3. 测试单个模块
```bash
# 测试导入
python -c "from rag_main import rag_answer; print('OK')"

# 测试API
python test_api_config.py

# 测试基本功能
python test_run.py
```

---

## 📞 获取帮助

如果以上方法都无法解决问题：

1. **查看详细错误信息**
   - 复制完整的错误信息
   - 查看 `rag_system.log` 文件

2. **检查系统要求**
   - Python 3.7+
   - 足够的磁盘空间（模型缓存）
   - 稳定的网络连接

3. **提供信息**
   - 错误信息
   - Python版本
   - 操作系统
   - 日志文件内容

---

## ✅ 快速检查清单

启动前检查：
- [ ] Python已安装（3.7+）
- [ ] 所有依赖已安装（`pip install -r requirements.txt`）
- [ ] API密钥已配置（`api_keys.py`）
- [ ] 在正确的目录运行
- [ ] 网络连接正常
- [ ] 端口8501未被占用

---

**记住：遇到问题时，先查看日志文件 `rag_system.log`，它通常包含详细的错误信息！**


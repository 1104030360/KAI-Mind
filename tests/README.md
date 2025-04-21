# 测试套件 Test Suite

## 概述

本测试套件为 Phase 1-1 Services Integration 创建，涵盖：

- **单元测试** (Unit Tests): 测试 Service 层的业务逻辑
- **集成测试** (Integration Tests): 测试 Blueprint API 路由的完整请求流程

## 目录结构

```
tests/
├── conftest.py                    # 共享 fixtures 和配置
├── pytest.ini                     # pytest 配置（项目根目录）
├── README.md                      # 本文件
│
├── unit/                          # 单元测试
│   └── services/
│       ├── test_config_service.py     # ConfigService 测试（22 测试）
│       ├── test_history_service.py    # HistoryService 测试（18 测试）
│       ├── test_ticket_service.py     # TicketService 新方法测试（8 测试）
│       └── test_cluster_service.py    # ClusterService 新方法测试（12 测试）
│
└── integration/                   # 集成测试
    └── test_api_routes.py         # Blueprint 路由测试（15+ 测试）
```

### 共享 Fixtures（節選）

| Fixture 名稱 | 用途 |
|--------------|------|
| `ticket_repository` | 以暫存檔案建立的 `TicketRepository`，避免測試污染正式進度檔 |
| `chat_repository`   | 指向 `tmp_path` 的 `ChatRepository`，供 RAG 測試讀寫 |
| `faiss_repository`  | 透過 monkeypatch 給定虛擬 KB 檔案的 `FAISSRepository` |
| `ci_helper`         | 設定 `OLLAMA_API_KEY` / `POWERAUTOMATE_*` 等 CI 必備環境，並回傳常用命令 |

## 安装测试依赖

```bash
pip install pytest pytest-mock pytest-cov
```

## 运行测试

### 运行所有测试
```bash
pytest
```

### 运行特定测试文件
```bash
# ConfigService 单元测试
pytest tests/unit/services/test_config_service.py

# HistoryService 单元测试
pytest tests/unit/services/test_history_service.py

# API 集成测试
pytest tests/integration/test_api_routes.py
```

### 运行特定测试类
```bash
pytest tests/unit/services/test_config_service.py::TestConfigService
```

### 运行特定测试方法
```bash
pytest tests/unit/services/test_config_service.py::TestConfigService::test_get_weight_config
```

### 按标记运行
```bash
# 仅运行单元测试
pytest -m unit

# 仅运行集成测试
pytest -m integration
```

### 显示详细输出
```bash
pytest -v -s
```

### 生成覆盖率报告
```bash
pytest --cov=services --cov=api --cov=core --cov-report=html
```

覆盖率报告将生成在 `htmlcov/index.html`

### CI / Coverage 指南

1. **必要环境变量**
   - `OLLAMA_API_KEY`
   - `POWERAUTOMATE_URL`
   - `POWERAUTOMATEANALYSIS_URL`
   - （可选）`POWERAUTOMATE_CLASSIFY_URL`
2. **CI 快速脚本**

```bash
export OLLAMA_API_KEY=fake-key
export POWERAUTOMATE_URL=https://example.com/mock
export POWERAUTOMATEANALYSIS_URL=https://example.com/mock-analysis
pytest -m "not slow" -q
pytest --maxfail=1 --cov=api --cov=agents --cov=core --cov=services --cov=utils --cov=gpt_utils --cov=gptChat.py
```

3. **GitHub Actions 範例**

```yaml
name: CI
on: [push, pull_request]
jobs:
  tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install -r requirements-test.txt
      - run: pytest -m "not slow" -q
        env:
          OLLAMA_API_KEY: ${{ secrets.OLLAMA_API_KEY }}
          POWERAUTOMATE_URL: ${{ secrets.POWERAUTOMATE_URL }}
          POWERAUTOMATEANALYSIS_URL: ${{ secrets.POWERAUTOMATEANALYSIS_URL }}
      - run: pytest --maxfail=1 --cov=api --cov=agents --cov=core --cov=services --cov=utils
```

## 测试覆盖范围

### ConfigService (test_config_service.py)
- ✅ Weight configuration (get/update/validation)
- ✅ Prompt configuration (get/update)
- ✅ Storage path management (get/update/validate)
- ✅ Sentence database CRUD operations
- ✅ GPT prompts CRUD operations
- ✅ Prompt map management
- ✅ Folder management (clear operations)
- **22 个测试用例**

### HistoryService (test_history_service.py)
- ✅ History listing (empty/with results/sorted)
- ✅ Result retrieval (success/not found)
- ✅ Result deletion (single/batch/with clustered files)
- ✅ Clear all history
- ✅ File path retrieval (result/json/original)
- ✅ Pagination (default/custom/empty)
- **18 个测试用例**

### TicketService (test_ticket_service.py)
- ✅ list_uploaded_files() - 文件列表（空/有文件/排序）
- ✅ _load_analysis_results() - 结果加载
- ✅ _trigger_kb_rebuild() - KB 重建触发
- ✅ upload_and_analyze() - 完整工作流程
- ✅ Error handling (invalid file/processing errors)
- **8 个测试用例**

### ClusterService (test_cluster_service.py)
- ✅ get_cluster_progress() - 进度追踪
- ✅ list_clustered_files() - 聚类文件列表
- ✅ check_unclustered_json_files() - 未聚类检查
- ✅ list_summary_files() - 摘要文件列表（分页）
- ✅ Error handling (invalid directory/pagination edge cases)
- **12 个测试用例**

### API Routes (test_api_routes.py)
- ✅ ConfigRoutes: GET/POST /config/* (3 测试)
- ✅ HistoryRoutes: GET/DELETE /history/* (5 测试)
- ✅ UploadRoutes: POST /upload, GET /uploaded-files (2 测试)
- ✅ ClusterRoutes: GET /cluster/* (3 测试)
- ✅ ChatRoutes: POST /chat/query, GET /chat/sessions (2 测试)
- **15+ 个测试用例**

**总计**: 75+ 测试用例

## 测试策略

### 单元测试
- **隔离性**: 使用 mock 和 fixtures 隔离外部依赖
- **速度**: 快速执行，无需真实文件系统或数据库
- **覆盖率**: 针对每个 Service 方法的正常路径和异常路径

### 集成测试
- **真实场景**: 测试完整的 HTTP 请求流程
- **Service 集成**: 验证 Blueprint 正确调用 Service
- **错误处理**: 测试 API 层的错误处理机制

### 性能测试

- `tests/performance/test_rag_performance.py` 提供 ChatRepository 追加寫入的微型基準，標記 `@pytest.mark.performance`，可在本機或 CI 選擇性執行：

```bash
pytest tests/performance/test_rag_performance.py -m performance -v
```

### Excel 跨平台策略

- 以 `openpyxl` 負責讀寫 / 格式化，`portalocker` 強化檔案鎖定，Windows 再搭配 `pywin32` 自動化。
- `tests/unit/utils/test_excel_utils_crossplatform.py` 覆蓋 `is_file_locked`、`apply_excel_formatting_local` 等 API，並以 `monkeypatch` 模擬 Windows/macOS/Linux 行為，確保同一套程式在 mac/Linux 上也可運作。

## 常见问题

### Q: 测试失败因为缺少依赖模块？
A: 确保安装了所有测试依赖：
```bash
pip install pytest pytest-mock pytest-cov
```

### Q: 如何跳过某些慢速测试？
A: 使用 `-m` 标记：
```bash
pytest -m "not slow"
```

### Q: 如何查看测试覆盖率？
A: 运行带覆盖率的测试：
```bash
pytest --cov=services --cov=api --cov-report=term
```

### Q: 测试需要真实的配置文件吗？
A: 不需要。测试使用 `conftest.py` 中的 fixtures 创建临时测试数据。

## 后续改进

Phase 1-3 可以进一步增强测试：

1. **增加测试覆盖率**
   - 当前覆盖新增和修改的方法
   - 可扩展到覆盖所有 Service 方法

2. **性能测试**
   - 添加性能基准测试
   - 测试大数据量场景

3. **端到端测试**
   - 使用 Selenium 测试完整用户流程
   - 测试前端交互

4. **持续集成**
   - 在 CI/CD 管道中自动运行测试
   - 生成测试报告和覆盖率徽章

## 贡献指南

添加新测试时：

1. **单元测试**: 放在 `tests/unit/services/test_<service>_service.py`
2. **集成测试**: 放在 `tests/integration/test_<feature>.py`
3. **遵循命名规范**: `test_<method_name>_<scenario>()`
4. **添加文档字符串**: 说明测试目的
5. **使用 fixtures**: 共享测试数据和配置

示例：
```python
def test_method_name_success(self, service_fixture):
    """Test method_name with valid input"""
    # Arrange
    expected = "result"

    # Act
    result = service_fixture.method_name()

    # Assert
    assert result == expected
```

## 联系

如有问题或建议，请参考项目主 README 或联系项目维护者。

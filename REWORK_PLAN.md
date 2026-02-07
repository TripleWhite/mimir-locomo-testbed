# Mimir-LoCoMo 改造任务清单

## 状态: ✅ 已完成核心改造

**最后更新**: 2026-02-07

---

## 已完成 ✅

### Phase 1: 基础架构改造 ✅
- [x] 创建 Mimir 核心库 (`mimir_core/`)
  - [x] memory_extractor.py - 调用 LLM 提取记忆 (支持 OpenAI/Anthropic)
  - [x] memory_store.py - Chroma 向量存储封装
  - [x] memory_retriever.py - 向量召回 + 重排序
  - [x] context_builder.py - 构建注入上下文 (bullet/xml/natural 格式)
- [x] 添加模型配置支持（OpenAI/Anthropic）
- [x] 添加 Embedding 配置（OpenAI/本地）

### Phase 2: 前端功能完善 ✅
- [x] 创建版本管理页面 (`/versions`)
- [x] 版本表单：名称、描述、配置 JSON
- [x] 模型选择器支持：GPT-4/GPT-4o/Claude 3.5 等
- [x] 测试运行页面支持选择版本和场景

### Phase 3: 数据导入 ✅
- [x] 导入 LoCoMo 数据集到数据库 (10 个对话场景)
- [x] 场景管理页面 (`/scenarios`)
- [x] 场景详情查看

### Phase 4: 真实测试流程 ✅
- [x] 改造 `test_runner.py` 调用真正的 Mimir Core
- [x] 实时记录测试进度到数据库
- [x] 详细的测试报告页面 (`/results`)
- [x] 修复指标名称与 metrics API 对齐

---

## 系统状态

### 数据库状态
- Versions: 1 (Mimir-v0.1)
- Scenarios: 10 (LoCoMo 对话场景)
- Test Runs: 1 (已完成测试，369 次记忆提取)

### API 端点
| 端点 | 功能 |
|------|------|
| `GET /api/versions` | 列出所有版本 |
| `POST /api/versions` | 创建新版本 |
| `GET /api/scenarios` | 列出所有场景 |
| `POST /api/scenarios/import-locomo` | 导入 LoCoMo 数据 |
| `POST /api/test-runs` | 创建并运行测试 |
| `GET /api/test-runs/{id}` | 查看测试详情 |
| `GET /api/metrics/dashboard` | 仪表盘指标 |

---

## 待改进 (Future Work)

### 高优先级
- [ ] WebSocket 实时日志推送 (当前通过轮询)
- [ ] 测试结果可视化图表
- [ ] 多版本对比分析功能

### 中优先级
- [ ] 支持本地 Embedding 模型 (省去 API 调用)
- [ ] 批量测试运行 (同时测试多个场景)
- [ ] 测试配置模板 (快速创建常用配置)

### 低优先级
- [ ] Pinecone 云端向量存储支持
- [ ] 测试结果导出 (CSV/JSON)
- [ ] 测试历史趋势分析

---

## 快速开始

```bash
# 1. 安装后端依赖
cd backend
source venv/bin/activate

# 2. 安装前端依赖
cd ../frontend
npm install

# 3. 配置环境变量
cp .env.example .env
# 编辑 .env 添加你的 API Keys

# 4. 启动后端 (端口 8000)
cd ../backend
uvicorn app.main:app --reload

# 5. 启动前端 (端口 3000)
cd ../frontend
npm run dev

# 6. 访问 http://localhost:3000
```

---

## 技术栈
- **Backend**: FastAPI + SQLAlchemy + Chroma
- **Frontend**: Next.js 14 + TypeScript + Tailwind CSS
- **Vector DB**: Chroma (本地持久化)
- **LLM**: OpenAI API / Anthropic API / Kimi (OpenAI 兼容)
- **Database**: SQLite

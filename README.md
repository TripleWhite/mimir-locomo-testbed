# Mimir-LoCoMo 测试平台

用于测试和评估 Mimir 记忆层的可视化 Web 应用，基于 LoCoMo 长对话数据集。

## 架构概览

```
┌─────────────────────────────────────────────────────────────┐
│                    Mimir-LoCoMo 测试平台                     │
├─────────────────────────────────────────────────────────────┤
│  Frontend (Next.js)                                          │
│  ├── /versions    - 创建和管理 Mimir 版本                    │
│  ├── /scenarios   - 浏览 LoCoMo 测试场景                     │
│  ├── /test        - 运行测试                                 │
│  └── /results     - 查看测试结果                             │
├─────────────────────────────────────────────────────────────┤
│  Backend (FastAPI)                                           │
│  ├── API Routes (/api/versions, /api/test-runs, etc.)        │
│  └── Mimir Core (真正的记忆层实现)                            │
│      ├── memory_extractor.py  - 调用 LLM 提取记忆            │
│      ├── memory_store.py      - Chroma 向量存储              │
│      ├── memory_retriever.py  - 向量召回 + 重排序            │
│      └── context_builder.py   - 构建注入上下文               │
├─────────────────────────────────────────────────────────────┤
│  基础设施                                                    │
│  ├── SQLite - 关系数据存储                                   │
│  └── Chroma - 向量数据存储                                   │
└─────────────────────────────────────────────────────────────┘
```

## 与旧版本的区别

**旧版本 (静态模拟)**:
- `test_runner.py` 使用 `simulate_*` 函数
- 返回固定数值，不调用任何 LLM
- 无法真实评估 Mimir 效果

**新版本 (真实测试)**:
- `test_runner.py` 调用真正的 Mimir 核心
- 使用 OpenAI/Anthropic API 进行记忆提取
- 使用 Chroma 进行向量存储和召回
- 可以对比不同配置的真实效果

## 快速开始

### 1. 安装依赖

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cd ../frontend
npm install
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，添加你的 API Keys
```

### 3. 启动服务

```bash
# 后端 (端口 8000)
cd backend
source venv/bin/bin/activate
uvicorn app.main:app --reload

# 前端 (端口 3000)
cd frontend
npm run dev
```

### 4. 使用流程

1. **创建版本**: 访问 http://localhost:3000/versions
   - 配置 LLM (gpt-4o / claude-3.5-sonnet)
   - 配置 Embedding (text-embedding-3-small)
   - 配置召回参数 (top_k, threshold)
   - 配置上下文格式 (bullet / xml / natural)

2. **导入数据**: 调用 API 导入 LoCoMo 数据
   ```bash
   curl -X POST http://localhost:8000/api/scenarios/import \
     -H "Content-Type: application/json" \
     -d @data/locomo_sample.json
   ```

3. **运行测试**: 访问 http://localhost:3000/test
   - 选择 Mimir 版本
   - 选择测试场景
   - 开始测试

4. **查看结果**: 访问 http://localhost:3000/results

## Mimir 版本配置示例

### OpenAI 配置

```json
{
  "llm": {
    "provider": "openai",
    "model": "gpt-4o",
    "api_key": "sk-..."
  },
  "embedding": {
    "provider": "openai",
    "model": "text-embedding-3-small",
    "dimensions": 1536,
    "api_key": "sk-..."
  },
  "extraction": {
    "prompt": "default",
    "max_memories_per_turn": 5,
    "min_confidence": 0.6
  },
  "retrieval": {
    "top_k": 5,
    "threshold": 0.7,
    "use_reranking": false
  },
  "context": {
    "max_tokens": 2000,
    "format": "bullet"
  }
}
```

### New API 配置 (OpenAI 兼容格式)

```json
{
  "llm": {
    "provider": "newapi",
    "model": "claude-opus-4-5-20251101-thinking",
    "api_key": "sk-...",
    "base_url": "https://apim1tocn.cheapapi.ai/v1"
  },
  "embedding": {
    "provider": "openai",
    "model": "text-embedding-3-small",
    "dimensions": 1536,
    "api_key": "sk-..."
  },
  "extraction": {
    "prompt": "default",
    "max_memories_per_turn": 5,
    "min_confidence": 0.6
  },
  "retrieval": {
    "top_k": 5,
    "threshold": 0.7,
    "use_reranking": false
  },
  "context": {
    "max_tokens": 2000,
    "format": "bullet"
  }
}
```

支持的 provider:
- `openai` - OpenAI API
- `anthropic` - Anthropic Claude API
- `newapi` - 任意 OpenAI 兼容格式的 API（需要配置 `base_url`）

## 核心概念

### 产品 vs 模型

- **Mimir (产品)**: 记忆层逻辑 - 何时提取、如何存储、怎么召回、如何组织上下文
- **基础模型 (LLM)**: GPT-4/Claude - 提供语言理解和生成能力
- **测试平台**: 评估不同记忆策略的效果

### 测试指标

1. **记忆提取**
   - Extraction Count: 提取的记忆数量
   - Avg Confidence: 平均置信度
   - Type Distribution: 记忆类型分布

2. **上下文注入**
   - Recall: 相关记忆被召回的比例
   - Precision: 召回记忆中的相关比例
   - F1 Score: 综合指标

## 开发计划

- [x] Mimir Core 核心库
- [x] 版本管理 UI
- [x] 真实测试流程
- [ ] LoCoMo 数据导入工具
- [ ] 实时测试日志
- [ ] 更精细的指标计算
- [ ] 多轮对话模拟

## 技术栈

- **Frontend**: Next.js 14 + TypeScript + Tailwind CSS + shadcn/ui
- **Backend**: FastAPI + SQLAlchemy
- **Vector DB**: Chroma
- **LLM**: OpenAI API / Anthropic API / New API (OpenAI兼容)
- **Database**: SQLite

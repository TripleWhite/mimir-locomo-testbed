#!/bin/bash
# start-dev.sh - 启动开发环境

echo "🚀 启动 Mimir-LoCoMo 测试平台..."

# 启动后端
echo "📦 启动后端服务..."
cd backend
python -m venv venv 2>/dev/null || true
source venv/bin/activate
pip install -r requirements.txt -q
python -c "from app.database import engine, Base; Base.metadata.create_all(bind=engine)" 2>/dev/null || true

# 后台启动 uvicorn
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
echo "✅ 后端启动成功 (PID: $BACKEND_PID)"

cd ..

# 启动前端
echo "🎨 启动前端服务..."
cd frontend
npm install &>/dev/null || true
npm run dev &
FRONTEND_PID=$!
echo "✅ 前端启动成功 (PID: $FRONTEND_PID)"

cd ..

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  🌐 前端: http://localhost:3000"
echo "  🔌 后端 API: http://localhost:8000"
echo "  📚 API 文档: http://localhost:8000/docs"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "按 Ctrl+C 停止所有服务"
echo ""

# 等待用户中断
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT
wait

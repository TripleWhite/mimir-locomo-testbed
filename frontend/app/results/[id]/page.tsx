"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  Brain,
  ChevronLeft,
  Loader2,
  CheckCircle,
  XCircle,
  Clock,
  Database,
  Activity,
  TrendingUp,
} from "lucide-react";
import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface TestRunDetail {
  id: number;
  status: string;
  started_at: string;
  completed_at?: string;
  version: {
    name: string;
    config: Record<string, any>;
  };
  scenario: {
    name: string;
    turn_count: number;
    session_count: number;
  };
  extractions: Array<{
    turn_index: number;
    session_index: number;
    extracted_memories: Array<Record<string, any>>;
  }>;
  injections: Array<{
    query: string;
    injected_memories: Array<Record<string, any>>;
    recall_score?: number;
    precision_score?: number;
  }>;
  metrics: Array<{
    metric_type: string;
    value: number;
    details?: Record<string, any>;
  }>;
}

export default function ResultDetailPage() {
  const params = useParams();
  const runId = params.id as string;

  const [run, setRun] = useState<TestRunDetail | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (runId) {
      fetchRunDetail();
    }
  }, [runId]);

  const fetchRunDetail = async () => {
    try {
      const [runRes, extractionsRes, injectionsRes, metricsRes] =
        await Promise.all([
          axios.get(`${API_URL}/api/test-runs/${runId}`),
          axios.get(`${API_URL}/api/test-runs/${runId}/extractions`),
          axios.get(`${API_URL}/api/test-runs/${runId}/injections`),
          axios.get(`${API_URL}/api/metrics/runs/${runId}`),
        ]);

      setRun({
        ...runRes.data,
        extractions: extractionsRes.data,
        injections: injectionsRes.data,
        metrics: metricsRes.data.metrics,
      });
    } catch (error) {
      console.error("Failed to fetch run detail:", error);
    } finally {
      setLoading(false);
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "completed":
        return <CheckCircle className="w-6 h-6 text-green-600" />;
      case "failed":
        return <XCircle className="w-6 h-6 text-red-600" />;
      case "running":
        return <Loader2 className="w-6 h-6 animate-spin text-blue-600" />;
      default:
        return <Clock className="w-6 h-6 text-gray-400" />;
    }
  };

  const getMetricValue = (type: string) => {
    const metric = run?.metrics?.find((m) => m.metric_type === type);
    return metric ? `${(metric.value * 100).toFixed(1)}%` : "N/A";
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
      </div>
    );
  }

  if (!run) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <XCircle className="w-12 h-12 text-red-600 mx-auto mb-4" />
          <p className="text-gray-600">测试运行未找到</p>
          <Link
            href="/results"
            className="text-blue-600 hover:text-blue-800 mt-4 inline-block"
          >
            返回结果列表
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center gap-4">
            <Link
              href="/results"
              className="flex items-center gap-2 text-gray-600 hover:text-gray-900"
            >
              <ChevronLeft className="w-5 h-5" />
              返回
            </Link>
            <div className="flex items-center gap-3">
              <div className="bg-purple-600 p-2 rounded-lg">
                <Brain className="w-6 h-6 text-white" />
              </div>
              <h1 className="text-xl font-bold text-gray-900">
                测试详情 #{run.id}
              </h1>
              <div className="flex items-center gap-2 ml-4">
                {getStatusIcon(run.status)}
                <span className="text-sm text-gray-600">{run.status}</span>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Overview Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <div className="flex items-center gap-3 mb-2">
              <Database className="w-5 h-5 text-blue-600" />
              <span className="text-sm text-gray-600">版本</span>
            </div>
            <p className="text-lg font-semibold text-gray-900">{run.version.name}</p>
          </div>

          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <div className="flex items-center gap-3 mb-2">
              <Activity className="w-5 h-5 text-green-600" />
              <span className="text-sm text-gray-600">场景</span>
            </div>
            <p className="text-lg font-semibold text-gray-900">
              {run.scenario.name}
            </p>
          </div>

          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <div className="flex items-center gap-3 mb-2">
              <TrendingUp className="w-5 h-5 text-purple-600" />
              <span className="text-sm text-gray-600">Recall</span>
            </div>
            <p className="text-lg font-semibold text-gray-900">
              {getMetricValue("extraction_recall")}
            </p>
          </div>

          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <div className="flex items-center gap-3 mb-2">
              <TrendingUp className="w-5 h-5 text-orange-600" />
              <span className="text-sm text-gray-600">Precision</span>
            </div>
            <p className="text-lg font-semibold text-gray-900">
              {getMetricValue("extraction_precision")}
            </p>
          </div>
        </div>

        {/* Two Column Layout */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Memory Extractions */}
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">
              记忆提取 ({run.extractions?.length || 0})
            </h2>
            <div className="space-y-3 max-h-96 overflow-y-auto">
              {run.extractions?.slice(0, 20).map((ext, idx) => (
                <div
                  key={idx}
                  className="p-3 bg-gray-50 rounded-lg border border-gray-100"
                >
                  <div className="flex items-center gap-2 mb-2">
                    <span className="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded">
                      Session {ext.session_index}
                    </span>
                    <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded">
                      Turn {ext.turn_index}
                    </span>
                  </div>
                  <div className="space-y-1">
                    {ext.extracted_memories.map((mem, midx) => (
                      <div key={midx} className="text-sm text-gray-700">
                        • {mem.content?.substring(0, 100)}...
                      </div>
                    ))}
                  </div>
                </div>
              ))}
              {run.extractions?.length > 20 && (
                <p className="text-center text-sm text-gray-500 py-2">
                  还有 {run.extractions.length - 20} 条...
                </p>
              )}
            </div>
          </div>

          {/* Context Injections */}
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">
              上下文注入 ({run.injections?.length || 0})
            </h2>
            <div className="space-y-3 max-h-96 overflow-y-auto">
              {run.injections?.map((inj, idx) => (
                <div
                  key={idx}
                  className="p-3 bg-gray-50 rounded-lg border border-gray-100"
                >
                  <p className="font-medium text-gray-900 mb-2">Q: {inj.query}</p>
                  <div className="flex items-center gap-4 text-sm">
                    <span className="text-gray-600">
                      Recall: {inj.recall_score ? `${(inj.recall_score * 100).toFixed(0)}%` : "N/A"}
                    </span>
                    <span className="text-gray-600">
                      Precision:{" "}
                      {inj.precision_score
                        ? `${(inj.precision_score * 100).toFixed(0)}%`
                        : "N/A"}
                    </span>
                  </div>
                  <div className="mt-2 text-sm text-gray-600">
                    注入 {inj.injected_memories?.length || 0} 条记忆
                  </div>
                </div>
              ))}
              {(!run.injections || run.injections.length === 0) && (
                <p className="text-gray-500 text-center py-8">暂无注入记录</p>
              )}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

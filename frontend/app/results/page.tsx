"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  Brain,
  ChevronLeft,
  BarChart3,
  Loader2,
  CheckCircle,
  XCircle,
  Clock,
  Activity,
} from "lucide-react";
import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface TestRun {
  id: number;
  status: string;
  started_at: string;
  completed_at?: string;
  version?: {
    name: string;
  };
  scenario?: {
    name: string;
  };
}

export default function ResultsPage() {
  const [runs, setRuns] = useState<TestRun[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchRuns();
  }, []);

  const fetchRuns = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/test-runs/`);
      setRuns(response.data);
    } catch (error) {
      console.error("Failed to fetch runs:", error);
    } finally {
      setLoading(false);
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "completed":
        return <CheckCircle className="w-5 h-5 text-green-600" />;
      case "failed":
        return <XCircle className="w-5 h-5 text-red-600" />;
      case "running":
        return <Loader2 className="w-5 h-5 animate-spin text-blue-600" />;
      default:
        return <Clock className="w-5 h-5 text-gray-400" />;
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case "completed":
        return "已完成";
      case "failed":
        return "失败";
      case "running":
        return "运行中";
      case "pending":
        return "等待中";
      default:
        return status;
    }
  };

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleString("zh-CN");
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center gap-4">
            <Link
              href="/"
              className="flex items-center gap-2 text-gray-600 hover:text-gray-900"
>
              <ChevronLeft className="w-5 h-5" />
              返回
            </Link>
            <div className="flex items-center gap-3">
              <div className="bg-purple-600 p-2 rounded-lg">
                <Brain className="w-6 h-6 text-white" />
              </div>
              <h1 className="text-xl font-bold text-gray-900">测试结果</h1>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {loading ? (
          <div className="flex justify-center py-12">
            <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
          </div>
        ) : runs.length === 0 ? (
          <div className="text-center py-12 bg-white rounded-xl border border-gray-200">
            <Activity className="w-12 h-12 text-gray-400 mx-auto mb-4" />
            <p className="text-gray-600 mb-4">暂无测试记录</p>
            <Link
              href="/test"
              className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700"
>
              运行首个测试
            </Link>
          </div>
        ) : (
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
            <table className="w-full">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="text-left py-3 px-4 text-sm font-medium text-gray-600">
                    ID
                  </th>
                  <th className="text-left py-3 px-4 text-sm font-medium text-gray-600">
                    版本
                  </th>
                  <th className="text-left py-3 px-4 text-sm font-medium text-gray-600">
                    场景
                  </th>
                  <th className="text-left py-3 px-4 text-sm font-medium text-gray-600">
                    状态
                  </th>
                  <th className="text-left py-3 px-4 text-sm font-medium text-gray-600">
                    开始时间
                  </th>
                  <th className="text-right py-3 px-4 text-sm font-medium text-gray-600">
                    操作
                  </th>
                </tr>
              </thead>
              <tbody>
                {runs.map((run) => (
                  <tr
                    key={run.id}
                    className="border-b border-gray-100 hover:bg-gray-50"
                  >
                    <td className="py-3 px-4 text-sm text-gray-900">{run.id}</td>
                    <td className="py-3 px-4 text-sm text-gray-900">
                      {run.version?.name || "未知版本"}
                    </td>
                    <td className="py-3 px-4 text-sm text-gray-600">
                      {run.scenario?.name || "未知场景"}
                    </td>
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-2">
                        {getStatusIcon(run.status)}
                        <span className="text-sm text-gray-600">
                          {getStatusText(run.status)}
                        </span>
                      </div>
                    </td>
                    <td className="py-3 px-4 text-sm text-gray-600">
                      {formatDate(run.started_at)}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <Link
                        href={`/results/${run.id}`}
                        className="text-blue-600 hover:text-blue-800 text-sm"
>
                        查看详情 →
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>
    </div>
  );
}

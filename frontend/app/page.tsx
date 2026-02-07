"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  Brain,
  Database,
  Play,
  BarChart3,
  ChevronRight,
  Activity,
  Settings,
} from "lucide-react";
import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface DashboardData {
  total_test_runs: number;
  completed_test_runs: number;
  average_recall?: number;
  average_precision?: number;
  version_comparison: Array<{
    version_id: number;
    version_name: string;
    run_count: number;
    avg_recall?: number;
  }>;
}

export default function Home() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/metrics/dashboard`);
      setData(response.data);
    } catch (error) {
      console.error("Failed to fetch dashboard data:", error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="bg-blue-600 p-2 rounded-lg">
                <Brain className="w-6 h-6 text-white" />
              </div>
              <h1 className="text-xl font-bold text-gray-900">
                Mimir-LoCoMo 测试平台
              </h1>
            </div>
            <div className="text-sm text-gray-500">
              基于 LoCoMo 数据集的记忆层评估
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <StatCard
            title="总测试次数"
            value={data?.total_test_runs ?? 0}
            icon={Activity}
            color="blue"
            loading={loading}
          />
          <StatCard
            title="已完成测试"
            value={data?.completed_test_runs ?? 0}
            icon={Play}
            color="green"
            loading={loading}
          />
          <StatCard
            title="平均 Recall"
            value={data?.average_recall ? `${(data.average_recall * 100).toFixed(1)}%` : "N/A"}
            icon={Database}
            color="purple"
            loading={loading}
          />
          <StatCard
            title="平均 Precision"
            value={data?.average_precision ? `${(data.average_precision * 100).toFixed(1)}%` : "N/A"}
            icon={BarChart3}
            color="orange"
            loading={loading}
          />
        </div>

        {/* Navigation Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          <NavCard
            title="版本管理"
            description="创建和配置 Mimir 版本"
            icon={Settings}
            href="/versions"
            color="indigo"
          />
          <NavCard
            title="测试场景"
            description="浏览和管理 LoCoMo 测试场景"
            icon={Database}
            href="/scenarios"
            color="blue"
          />
          <NavCard
            title="运行测试"
            description="执行 Mimir 记忆层测试"
            icon={Play}
            href="/test"
            color="green"
          />
          <NavCard
            title="结果分析"
            description="查看测试结果和指标对比"
            icon={BarChart3}
            href="/results"
            color="purple"
          />
        </div>

        {/* Version Comparison */}
        <div className="mt-8 bg-white rounded-xl shadow-sm border border-gray-200 p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">版本对比</h2>
          {data?.version_comparison?.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-gray-200">
                    <th className="text-left py-3 px-4 text-sm font-medium text-gray-600">版本</th>
                    <th className="text-left py-3 px-4 text-sm font-medium text-gray-600">测试次数</th>
                    <th className="text-left py-3 px-4 text-sm font-medium text-gray-600">平均 Recall</th>
                  </tr>
                </thead>
                <tbody>
                  {data.version_comparison.map((v) => (
                    <tr key={v.version_id} className="border-b border-gray-100">
                      <td className="py-3 px-4 text-sm text-gray-900">{v.version_name}</td>
                      <td className="py-3 px-4 text-sm text-gray-600">{v.run_count}</td>
                      <td className="py-3 px-4 text-sm text-gray-600">
                        {v.avg_recall ? `${(v.avg_recall * 100).toFixed(1)}%` : "N/A"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="text-center py-8 text-gray-500">
              暂无版本对比数据，请先创建版本并运行测试
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

function StatCard({
  title,
  value,
  icon: Icon,
  color,
  loading,
}: {
  title: string;
  value: string | number;
  icon: React.ComponentType<{ className?: string }>;
  color: string;
  loading: boolean;
}) {
  const colorClasses: Record<string, string> = {
    blue: "bg-blue-50 text-blue-600",
    green: "bg-green-50 text-green-600",
    purple: "bg-purple-50 text-purple-600",
    orange: "bg-orange-50 text-orange-600",
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-gray-600">{title}</p>
          <p className="text-2xl font-bold text-gray-900 mt-1">
            {loading ? "-" : value}
          </p>
        </div>
        <div className={`p-3 rounded-lg ${colorClasses[color]}`}>
          <Icon className="w-6 h-6" />
        </div>
      </div>
    </div>
  );
}

function NavCard({
  title,
  description,
  icon: Icon,
  href,
  color,
}: {
  title: string;
  description: string;
  icon: React.ComponentType<{ className?: string }>;
  href: string;
  color: string;
}) {
  const colorClasses: Record<string, string> = {
    indigo: "bg-indigo-600 hover:bg-indigo-700",
    blue: "bg-blue-600 hover:bg-blue-700",
    green: "bg-green-600 hover:bg-green-700",
    purple: "bg-purple-600 hover:bg-purple-700",
  };

  return (
    <Link
      href={href}
      className="block bg-white rounded-xl shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow"
    >
      <div className="flex items-start justify-between">
        <div>
          <div className={`inline-flex p-3 rounded-lg ${colorClasses[color]} text-white mb-4`}>
            <Icon className="w-6 h-6" />
          </div>
          <h3 className="text-lg font-semibold text-gray-900">{title}</h3>
          <p className="text-sm text-gray-600 mt-1">{description}</p>
        </div>
        <ChevronRight className="w-5 h-5 text-gray-400" />
      </div>
    </Link>
  );
}

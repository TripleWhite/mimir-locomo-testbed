"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  Brain,
  ChevronLeft,
  Play,
  Loader2,
  CheckCircle,
  AlertCircle,
  Settings,
  Database,
} from "lucide-react";
import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Version {
  id: number;
  name: string;
  description?: string;
  config: Record<string, any>;
}

interface Scenario {
  id: number;
  name: string;
  locomo_id: string;
}

export default function TestPage() {
  const searchParams = useSearchParams();
  const preselectedScenario = searchParams.get("scenario");

  const [versions, setVersions] = useState<Version[]>([]);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [selectedVersion, setSelectedVersion] = useState<string>("");
  const [selectedScenario, setSelectedScenario] = useState<string>(
    preselectedScenario || ""
  );
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<{ runId: number } | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [versionsRes, scenariosRes] = await Promise.all([
        axios.get(`${API_URL}/api/versions/`),
        axios.get(`${API_URL}/api/scenarios/`),
      ]);
      setVersions(versionsRes.data);
      setScenarios(scenariosRes.data);
    } catch (error) {
      console.error("Failed to fetch data:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleRunTest = async () => {
    if (!selectedVersion || !selectedScenario) return;

    setRunning(true);
    try {
      const response = await axios.post(`${API_URL}/api/test-runs/`, {
        version_id: parseInt(selectedVersion),
        scenario_id: parseInt(selectedScenario),
        config: {},
      });
      setResult({ runId: response.data.id });
    } catch (error) {
      console.error("Failed to start test:", error);
    } finally {
      setRunning(false);
    }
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
              <div className="bg-green-600 p-2 rounded-lg">
                <Brain className="w-6 h-6 text-white" />
              </div>
              <h1 className="text-xl font-bold text-gray-900">运行测试</h1>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {loading ? (
          <div className="flex justify-center py-12">
            <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
          </div>
        ) : (
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            {result ? (
              <div className="text-center py-8">
                <CheckCircle className="w-16 h-16 text-green-600 mx-auto mb-4" />
                <h2 className="text-xl font-semibold text-gray-900 mb-2">
                  测试已启动
                </h2>
                <p className="text-gray-600 mb-6">
                  测试运行 ID: {result.runId}
                </p>
                <div className="flex justify-center gap-4">
                  <Link
                    href={`/results/${result.runId}`}
                    className="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700"
                  >
                    查看结果
                  </Link>
                  <button
                    onClick={() => setResult(null)}
                    className="bg-gray-100 text-gray-700 px-6 py-2 rounded-lg hover:bg-gray-200"
                  >
                    运行新测试
                  </button>
                </div>
              </div>
            ) : (
              <>
                <div className="mb-6">
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    <div className="flex items-center gap-2">
                      <Settings className="w-4 h-4" />
                      选择 Mimir 版本
                    </div>
                  </label>
                  <select
                    value={selectedVersion}
                    onChange={(e) => setSelectedVersion(e.target.value)}
                    className="w-full border border-gray-300 rounded-lg px-4 py-2 focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                  >
                    <option value="">请选择版本...</option>
                    {versions.map((v) => (
                      <option key={v.id} value={v.id}>
                        {v.name}
                      </option>
                    ))}
                  </select>
                  {versions.length === 0 && (
                    <p className="text-sm text-amber-600 mt-2">
                      <AlertCircle className="w-4 h-4 inline mr-1" />
                      暂无版本，请先创建版本
                    </p>
                  )}
                </div>

                <div className="mb-6">
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    <div className="flex items-center gap-2">
                      <Database className="w-4 h-4" />
                      选择测试场景
                    </div>
                  </label>
                  <select
                    value={selectedScenario}
                    onChange={(e) => setSelectedScenario(e.target.value)}
                    className="w-full border border-gray-300 rounded-lg px-4 py-2 focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                  >
                    <option value="">请选择场景...</option>
                    {scenarios.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name} ({s.locomo_id})
                      </option>
                    ))}
                  </select>
                  {scenarios.length === 0 && (
                    <p className="text-sm text-amber-600 mt-2">
                      <AlertCircle className="w-4 h-4 inline mr-1" />
                      暂无场景，请先导入 LoCoMo 数据
                    </p>
                  )}
                </div>

                <button
                  onClick={handleRunTest}
                  disabled={
                    !selectedVersion ||
                    !selectedScenario ||
                    running ||
                    versions.length === 0 ||
                    scenarios.length === 0
                  }
                  className="w-full flex items-center justify-center gap-2 bg-green-600 text-white py-3 rounded-lg hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {running ? (
                    <>
                      <Loader2 className="w-5 h-5 animate-spin" />
                      启动测试中...
                    </>
                  ) : (
                    <>
                      <Play className="w-5 h-5" />
                      开始测试
                    </>
                  )}
                </button>
              </>
            )}
          </div>
        )}
      </main>
    </div>
  );
}

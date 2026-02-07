"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Brain,
  ChevronLeft,
  Plus,
  Settings,
  Trash2,
  ExternalLink,
  Loader2,
  AlertCircle,
  CheckCircle,
  Code,
} from "lucide-react";
import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Version {
  id: number;
  name: string;
  description?: string;
  config: VersionConfig;
  created_at: string;
}

interface VersionConfig {
  llm: {
    provider: string;
    model: string;
    api_key?: string;
    base_url?: string; // 用于 New API 等自定义 OpenAI 兼容服务
  };
  embedding: {
    provider: string;
    model: string;
    dimensions: number;
    api_key?: string;
  };
  extraction: {
    prompt: string;
    max_memories_per_turn: number;
    min_confidence: number;
  };
  retrieval: {
    top_k: number;
    threshold: number;
    use_reranking: boolean;
  };
  context: {
    max_tokens: number;
    format: string;
  };
}

const DEFAULT_CONFIG: VersionConfig = {
  llm: {
    provider: "openai", // 可选: "openai" | "anthropic" | "newapi"
    model: "gpt-4o",
    // base_url: "https://apim1tocn.cheapapi.ai/v1", // 仅用于 newapi
  },
  embedding: {
    provider: "openai",
    model: "text-embedding-3-small",
    dimensions: 1536,
  },
  extraction: {
    prompt: "default",
    max_memories_per_turn: 5,
    min_confidence: 0.6,
  },
  retrieval: {
    top_k: 5,
    threshold: 0.7,
    use_reranking: false,
  },
  context: {
    max_tokens: 2000,
    format: "bullet",
  },
};

export default function VersionsPage() {
  const router = useRouter();
  const [versions, setVersions] = useState<Version[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [creating, setCreating] = useState(false);

  // Form state
  const [formData, setFormData] = useState({
    name: "",
    description: "",
    config: JSON.stringify(DEFAULT_CONFIG, null, 2),
  });
  const [configError, setConfigError] = useState("");

  useEffect(() => {
    fetchVersions();
  }, []);

  const fetchVersions = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/versions/`);
      setVersions(response.data);
    } catch (error) {
      console.error("Failed to fetch versions:", error);
    } finally {
      setLoading(false);
    }
  };

  const validateConfig = (configStr: string): VersionConfig | null => {
    try {
      const config = JSON.parse(configStr);
      // 基本验证
      if (!config.llm?.provider || !config.llm?.model) {
        setConfigError("LLM 配置不完整");
        return null;
      }
      if (!config.embedding?.provider || !config.embedding?.model) {
        setConfigError("Embedding 配置不完整");
        return null;
      }
      setConfigError("");
      return config;
    } catch (e) {
      setConfigError("JSON 格式错误");
      return null;
    }
  };

  const handleCreate = async () => {
    const config = validateConfig(formData.config);
    if (!config) return;

    setCreating(true);
    try {
      await axios.post(`${API_URL}/api/versions/`, {
        name: formData.name,
        description: formData.description,
        config,
      });
      setShowCreateForm(false);
      setFormData({
        name: "",
        description: "",
        config: JSON.stringify(DEFAULT_CONFIG, null, 2),
      });
      fetchVersions();
    } catch (error) {
      console.error("Failed to create version:", error);
      alert("创建失败，请检查配置");
    } finally {
      setCreating(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm("确定要删除这个版本吗？")) return;

    try {
      await axios.delete(`${API_URL}/api/versions/${id}`);
      fetchVersions();
    } catch (error) {
      console.error("Failed to delete version:", error);
      alert("删除失败");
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
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <Link
                href="/"
                className="flex items-center gap-2 text-gray-600 hover:text-gray-900"
              >
                <ChevronLeft className="w-5 h-5" />
                返回
              </Link>
              <div className="flex items-center gap-3">
                <div className="bg-indigo-600 p-2 rounded-lg">
                  <Settings className="w-6 h-6 text-white" />
                </div>
                <h1 className="text-xl font-bold text-gray-900">Mimir 版本管理</h1>
              </div>
            </div>
            <button
              onClick={() => setShowCreateForm(true)}
              className="flex items-center gap-2 bg-indigo-600 text-white px-4 py-2 rounded-lg hover:bg-indigo-700"
            >
              <Plus className="w-4 h-4" />
              新建版本
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {loading ? (
          <div className="flex justify-center py-12">
            <Loader2 className="w-8 h-8 animate-spin text-indigo-600" />
          </div>
        ) : showCreateForm ? (
          /* Create Form */
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-6">新建 Mimir 版本</h2>

            <div className="space-y-6">
              {/* Name */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  版本名称 *
                </label>
                <input
                  type="text"
                  value={formData.name}
                  onChange={(e) =>
                    setFormData({ ...formData, name: e.target.value })
                  }
                  placeholder="例如：Mimir-v0.1"
                  className="w-full border border-gray-300 rounded-lg px-4 py-2 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                />
              </div>

              {/* Description */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  描述
                </label>
                <textarea
                  value={formData.description}
                  onChange={(e) =>
                    setFormData({ ...formData, description: e.target.value })
                  }
                  placeholder="描述这个版本的配置特点..."
                  rows={3}
                  className="w-full border border-gray-300 rounded-lg px-4 py-2 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                />
              </div>

              {/* Config JSON */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  <div className="flex items-center gap-2">
                    <Code className="w-4 h-4" />
                    配置 (JSON) *
                  </div>
                </label>
                <textarea
                  value={formData.config}
                  onChange={(e) =>
                    setFormData({ ...formData, config: e.target.value })
                  }
                  rows={20}
                  className="w-full border border-gray-300 rounded-lg px-4 py-2 font-mono text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                />
                {configError && (
                  <p className="text-sm text-red-600 mt-2 flex items-center gap-1">
                    <AlertCircle className="w-4 h-4" />
                    {configError}
                  </p>
                )}
              </div>

              {/* Actions */}
              <div className="flex justify-end gap-4">
                <button
                  onClick={() => setShowCreateForm(false)}
                  className="px-4 py-2 text-gray-600 hover:text-gray-900"
                >
                  取消
                </button>
                <button
                  onClick={handleCreate}
                  disabled={creating || !formData.name || configError}
                  className="flex items-center gap-2 bg-indigo-600 text-white px-6 py-2 rounded-lg hover:bg-indigo-700 disabled:opacity-50"
                >
                  {creating ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      创建中...
                    </>
                  ) : (
                    <>
                      <CheckCircle className="w-4 h-4" />
                      创建版本
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        ) : versions.length === 0 ? (
          /* Empty State */
          <div className="text-center py-12 bg-white rounded-xl border border-gray-200">
            <Brain className="w-12 h-12 text-gray-400 mx-auto mb-4" />
            <p className="text-gray-600 mb-4">暂无 Mimir 版本</p>
            <button
              onClick={() => setShowCreateForm(true)}
              className="bg-indigo-600 text-white px-4 py-2 rounded-lg hover:bg-indigo-700"
            >
              创建第一个版本
            </button>
          </div>
        ) : (
          /* Versions List */
          <div className="space-y-4">
            {versions.map((version) => (
              <div
                key={version.id}
                className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow"
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-2">
                      <h3 className="text-lg font-semibold text-gray-900">
                        {version.name}
                      </h3>
                      <span className="text-sm text-gray-500">
                        ID: {version.id}
                      </span>
                    </div>

                    {version.description && (
                      <p className="text-gray-600 mb-3">{version.description}</p>
                    )}

                    {/* Config Summary */}
                    <div className="flex flex-wrap gap-2 mb-3">
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                        LLM: {version.config?.llm?.model || "unknown"}
                      </span>
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
                        Embedding: {version.config?.embedding?.model || "unknown"}
                      </span>
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-purple-100 text-purple-800">
                        Top-K: {version.config?.retrieval?.top_k || "-"}
                      </span>
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
                        Format: {version.config?.context?.format || "-"}
                      </span>
                    </div>

                    <p className="text-sm text-gray-500">
                      创建于 {formatDate(version.created_at)}
                    </p>
                  </div>

                  <div className="flex items-center gap-2">
                    <Link
                      href={`/test?version=${version.id}`}
                      className="flex items-center gap-1 text-indigo-600 hover:text-indigo-800 text-sm"
                    >
                      <ExternalLink className="w-4 h-4" />
                      测试
                    </Link>
                    <button
                      onClick={() => handleDelete(version.id)}
                      className="p-2 text-red-600 hover:text-red-800 hover:bg-red-50 rounded-lg"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}

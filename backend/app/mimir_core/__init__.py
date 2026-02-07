"""
Mimir Core - 记忆层核心库

这是 Mimir 记忆层的产品实现，提供：
1. 记忆提取 (Memory Extraction)
2. 向量存储 (Vector Storage)
3. 记忆召回 (Memory Retrieval)
4. 上下文构建 (Context Building)
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import json


@dataclass
class MemoryItem:
    """单个记忆项"""
    id: str
    content: str
    source: str  # 来源：对话轮次ID
    session_id: str
    turn_id: int
    memory_type: str  # fact, preference, event, task
    confidence: float
    timestamp: datetime
    embedding: Optional[List[float]] = None
    metadata: Dict[str, Any] = None


@dataclass
class ExtractionResult:
    """记忆提取结果"""
    memories: List[MemoryItem]
    raw_response: str
    tokens_used: int


@dataclass
class RetrievalResult:
    """记忆召回结果"""
    memories: List[MemoryItem]
    scores: List[float]
    query_embedding: List[float]


@dataclass
class MimirConfig:
    """Mimir 配置"""
    # LLM 配置
    llm_provider: str  # "openai" | "anthropic" | "newapi"
    llm_model: str  # "gpt-4", "gpt-4o", "claude-3-5-sonnet-20241022", "claude-opus-4-5-20251101-thinking"
    llm_api_key: str
    llm_base_url: Optional[str] = None  # 自定义 base_url (用于 New API 等兼容 OpenAI 格式的服务)
    
    # Embedding 配置
    embedding_provider: str  # "openai"
    embedding_model: str  # "text-embedding-3-small"
    embedding_api_key: str
    embedding_dimensions: int = 1536
    
    # 提取配置
    extraction_prompt: str = "default"
    max_memories_per_turn: int = 5
    min_confidence: float = 0.6
    
    # 召回配置
    retrieval_top_k: int = 5
    retrieval_threshold: float = 0.7
    use_reranking: bool = False
    
    # 上下文配置
    max_context_tokens: int = 2000
    context_format: str = "bullet"  # "bullet" | "xml" | "natural"


class MimirMemoryLayer:
    """
    Mimir 记忆层主类
    
    使用示例：
        config = MimirConfig(
            llm_provider="openai",
            llm_model="gpt-4o",
            llm_api_key="sk-...",
            embedding_provider="openai",
            embedding_model="text-embedding-3-small",
            embedding_api_key="sk-..."
        )
        
        mimir = MimirMemoryLayer(config)
        
        # 提取记忆
        result = await mimir.extract_memories(
            text="我喜欢吃川菜",
            speaker="user",
            session_id="session_1",
            turn_id=5
        )
        
        # 存储记忆
        await mimir.store_memories(result.memories)
        
        # 召回记忆
        retrieved = await mimir.retrieve_memories("他喜欢吃什么？")
        
        # 构建上下文
        context = mimir.build_context(retrieved.memories)
    """
    
    def __init__(self, config: MimirConfig):
        self.config = config
        self._extractor = None
        self._store = None
        self._retriever = None
        self._builder = None
    
    async def _get_extractor(self):
        """懒加载提取器"""
        if self._extractor is None:
            from .memory_extractor import MemoryExtractor
            self._extractor = MemoryExtractor(self.config)
        return self._extractor
    
    async def _get_store(self):
        """懒加载存储"""
        if self._store is None:
            from .memory_store import MemoryStore
            self._store = MemoryStore(self.config)
        return self._store
    
    async def _get_retriever(self):
        """懒加载召回器"""
        if self._retriever is None:
            from .memory_retriever import MemoryRetriever
            self._retriever = MemoryRetriever(self.config, await self._get_store())
        return self._retriever
    
    async def _get_builder(self):
        """懒加载上下文构建器"""
        if self._builder is None:
            from .context_builder import ContextBuilder
            self._builder = ContextBuilder(self.config)
        return self._builder
    
    async def extract_memories(
        self,
        text: str,
        speaker: str,
        session_id: str,
        turn_id: int,
        context: Optional[str] = None
    ) -> ExtractionResult:
        """
        从对话中提取记忆
        
        Args:
            text: 对话内容
            speaker: 说话者 (user/assistant)
            session_id: 会话ID
            turn_id: 轮次ID
            context: 可选的上下文信息
        
        Returns:
            ExtractionResult: 提取的记忆列表
        """
        extractor = await self._get_extractor()
        return await extractor.extract(
            text=text,
            speaker=speaker,
            session_id=session_id,
            turn_id=turn_id,
            context=context
        )
    
    async def store_memories(self, memories: List[MemoryItem]) -> None:
        """
        存储记忆到向量数据库

        Args:
            memories: 要存储的记忆列表
        """
        store = await self._get_store()
        store.store(memories)
    
    async def retrieve_memories(
        self,
        query: str,
        top_k: Optional[int] = None,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> RetrievalResult:
        """
        召回相关记忆
        
        Args:
            query: 查询文本
            top_k: 返回数量（默认使用配置）
            filter_dict: 过滤条件
        
        Returns:
            RetrievalResult: 召回的记忆和分数
        """
        retriever = await self._get_retriever()
        return await retriever.retrieve(
            query=query,
            top_k=top_k or self.config.retrieval_top_k,
            filter_dict=filter_dict
        )
    
    def build_context(
        self,
        memories: List[MemoryItem],
        max_tokens: Optional[int] = None
    ) -> str:
        """
        构建注入的上下文
        
        Args:
            memories: 要注入的记忆
            max_tokens: 最大token数
        
        Returns:
            str: 格式化后的上下文字符串
        """
        # 同步方法，不需要 async
        from .context_builder import ContextBuilder
        builder = ContextBuilder(self.config)
        return builder.build(memories, max_tokens)
    
    async def close(self):
        """关闭资源"""
        if self._store:
            self._store.close()


# 便捷函数：从 dict 创建 Mimir 实例
def create_mimir_from_config(config_dict: Dict[str, Any]) -> MimirMemoryLayer:
    """
    从配置字典创建 Mimir 实例
    
    Args:
        config_dict: 配置字典，通常来自数据库中的 version.config
    
    Returns:
        MimirMemoryLayer: 配置好的 Mimir 实例
    """
    config = MimirConfig(
        llm_provider=config_dict.get("llm", {}).get("provider", "openai"),
        llm_model=config_dict.get("llm", {}).get("model", "gpt-4o"),
        llm_api_key=config_dict.get("llm", {}).get("api_key", ""),
        llm_base_url=config_dict.get("llm", {}).get("base_url", None),
        embedding_provider=config_dict.get("embedding", {}).get("provider", "openai"),
        embedding_model=config_dict.get("embedding", {}).get("model", "text-embedding-3-small"),
        embedding_api_key=config_dict.get("embedding", {}).get("api_key", ""),
        embedding_dimensions=config_dict.get("embedding", {}).get("dimensions", 1536),
        extraction_prompt=config_dict.get("extraction", {}).get("prompt", "default"),
        max_memories_per_turn=config_dict.get("extraction", {}).get("max_memories_per_turn", 5),
        min_confidence=config_dict.get("extraction", {}).get("min_confidence", 0.6),
        retrieval_top_k=config_dict.get("retrieval", {}).get("top_k", 5),
        retrieval_threshold=config_dict.get("retrieval", {}).get("threshold", 0.7),
        use_reranking=config_dict.get("retrieval", {}).get("use_reranking", False),
        max_context_tokens=config_dict.get("context", {}).get("max_tokens", 2000),
        context_format=config_dict.get("context", {}).get("format", "bullet"),
    )
    return MimirMemoryLayer(config)

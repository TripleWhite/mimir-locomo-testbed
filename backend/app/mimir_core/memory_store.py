"""
Memory Store - 向量存储

使用 Chroma 进行本地向量存储
"""

import os
import json
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime

import chromadb
from chromadb.config import Settings
from openai import OpenAI

from . import MemoryItem, MimirConfig


class MemoryStore:
    """
    向量存储封装
    
    使用 Chroma 作为底层存储，支持：
    - 添加记忆（自动 Embedding）
    - 向量搜索
    - 按 ID 获取/删除
    """
    
    def __init__(self, config: MimirConfig, collection_name: str = "mimir_memories"):
        self.config = config
        self.collection_name = collection_name
        self._client: Optional[chromadb.ClientAPI] = None
        self._collection: Optional[chromadb.Collection] = None
        self._openai_client: Optional[OpenAI] = None

    def _get_client(self) -> chromadb.ClientAPI:
        """获取 Chroma 客户端"""
        if self._client is None:
            # 使用持久化存储
            persist_dir = os.path.join(os.getcwd(), "chroma_db")
            os.makedirs(persist_dir, exist_ok=True)

            self._client = chromadb.PersistentClient(
                path=persist_dir
            )
        return self._client

    def _get_collection(self) -> chromadb.Collection:
        """获取或创建集合"""
        if self._collection is None:
            client = self._get_client()
            self._collection = client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
        return self._collection
    
    def _get_openai_client(self) -> OpenAI:
        """获取 OpenAI 客户端用于 Embedding"""
        if self._openai_client is None:
            self._openai_client = OpenAI(api_key=self.config.embedding_api_key)
        return self._openai_client
    
    def _get_embedding(self, text: str) -> List[float]:
        """
        获取文本的 Embedding

        目前只支持 OpenAI，后续可扩展本地模型
        """
        client = self._get_openai_client()

        response = client.embeddings.create(
            model=self.config.embedding_model,
            input=text
        )

        return response.data[0].embedding
    
    def store(self, memories: List[MemoryItem]) -> None:
        """
        存储记忆到向量数据库

        Args:
            memories: 要存储的记忆列表
        """
        if not memories:
            return

        collection = self._get_collection()

        # 为每个记忆生成 Embedding
        ids = []
        documents = []
        embeddings = []
        metadatas = []

        for memory in memories:
            # 获取 embedding
            if memory.embedding is None:
                memory.embedding = self._get_embedding(memory.content)

            ids.append(memory.id)
            documents.append(memory.content)
            embeddings.append(memory.embedding)

            # 序列化 metadata
            metadata = {
                "source": memory.source,
                "session_id": memory.session_id,
                "turn_id": memory.turn_id,
                "memory_type": memory.memory_type,
                "confidence": memory.confidence,
                "timestamp": memory.timestamp.isoformat(),
                "metadata_json": json.dumps(memory.metadata or {})
            }
            metadatas.append(metadata)

        # 批量添加
        collection.add(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas
        )
    
    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[tuple[MemoryItem, float]]:
        """
        向量搜索

        Args:
            query_embedding: 查询向量
            top_k: 返回数量
            filter_dict: 过滤条件（如 {"memory_type": "fact"}）

        Returns:
            List[(MemoryItem, score)]: 记忆和相似度分数
        """
        collection = self._get_collection()

        # 执行搜索
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=filter_dict
        )
        
        # 解析结果
        memories_with_scores = []
        
        if results["ids"] and results["ids"][0]:
            for i, memory_id in enumerate(results["ids"][0]):
                document = results["documents"][0][i] if results["documents"] else ""
                metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                distance = results["distances"][0][i] if results["distances"] else 0.0
                
                # Chroma 返回的是距离，转换为相似度分数
                score = 1.0 - distance
                
                # 重建 MemoryItem
                memory = MemoryItem(
                    id=memory_id,
                    content=document,
                    source=metadata.get("source", ""),
                    session_id=metadata.get("session_id", ""),
                    turn_id=metadata.get("turn_id", 0),
                    memory_type=metadata.get("memory_type", "fact"),
                    confidence=metadata.get("confidence", 0.5),
                    timestamp=datetime.fromisoformat(metadata.get("timestamp", datetime.utcnow().isoformat())),
                    embedding=None,  # 搜索时不需要返回 embedding
                    metadata=json.loads(metadata.get("metadata_json", "{}"))
                )
                
                memories_with_scores.append((memory, score))
        
        return memories_with_scores
    
    def get_by_id(self, memory_id: str) -> Optional[MemoryItem]:
        """通过 ID 获取记忆"""
        collection = self._get_collection()

        result = collection.get(
            ids=[memory_id],
            include=["documents", "metadatas"]
        )
        
        if not result["ids"]:
            return None
        
        metadata = result["metadatas"][0]
        return MemoryItem(
            id=result["ids"][0],
            content=result["documents"][0],
            source=metadata.get("source", ""),
            session_id=metadata.get("session_id", ""),
            turn_id=metadata.get("turn_id", 0),
            memory_type=metadata.get("memory_type", "fact"),
            confidence=metadata.get("confidence", 0.5),
            timestamp=datetime.fromisoformat(metadata.get("timestamp", datetime.utcnow().isoformat())),
            metadata=json.loads(metadata.get("metadata_json", "{}"))
        )
    
    def delete(self, memory_id: str) -> bool:
        """删除记忆"""
        collection = self._get_collection()

        try:
            collection.delete(ids=[memory_id])
            return True
        except Exception:
            return False
    
    def clear(self) -> None:
        """清空所有记忆（危险操作）"""
        collection = self._get_collection()
        collection.delete(where={})
    
    def count(self) -> int:
        """获取记忆总数"""
        collection = self._get_collection()
        return collection.count()
    
    def close(self) -> None:
        """关闭连接"""
        if self._client:
            # Chroma 的 async 客户端不需要显式关闭
            pass

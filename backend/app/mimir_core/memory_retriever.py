"""
Memory Retriever - 记忆召回器

负责向量召回和相关性排序
"""

from typing import List, Optional, Dict, Any

from . import MemoryItem, RetrievalResult, MimirConfig
from .memory_store import MemoryStore


class MemoryRetriever:
    """
    记忆召回器
    
    功能：
    1. 向量相似度搜索
    2. 相关性阈值过滤
    3. 可选的重排序
    """
    
    def __init__(self, config: MimirConfig, store: MemoryStore):
        self.config = config
        self.store = store
        self._openai_client = None
    
    def _get_openai_client(self):
        """获取 OpenAI 客户端"""
        if self._openai_client is None:
            from openai import OpenAI
            self._openai_client = OpenAI(api_key=self.config.embedding_api_key)
        return self._openai_client
    
    def _get_query_embedding(self, query: str) -> List[float]:
        """获取查询的 Embedding"""
        client = self._get_openai_client()

        response = client.embeddings.create(
            model=self.config.embedding_model,
            input=query
        )

        return response.data[0].embedding
    
    async def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        filter_dict: Optional[Dict[str, Any]] = None,
        apply_threshold: bool = True
    ) -> RetrievalResult:
        """
        召回相关记忆
        
        Args:
            query: 查询文本
            top_k: 返回数量（默认使用配置）
            filter_dict: 过滤条件
            apply_threshold: 是否应用相似度阈值
        
        Returns:
            RetrievalResult: 召回结果
        """
        # 获取查询向量
        query_embedding = self._get_query_embedding(query)
        
        # 确定召回数量（重排序需要更多候选）
        k = top_k or self.config.retrieval_top_k
        if self.config.use_reranking:
            k = k * 2  # 重排序需要更多候选
        
        # 向量搜索
        memories_with_scores = self.store.search(
            query_embedding=query_embedding,
            top_k=k,
            filter_dict=filter_dict
        )
        
        # 应用阈值过滤
        if apply_threshold:
            threshold = self.config.retrieval_threshold
            memories_with_scores = [
                (m, s) for m, s in memories_with_scores
                if s >= threshold
            ]
        
        # 可选：重排序
        if self.config.use_reranking and memories_with_scores:
            memories_with_scores = await self._rerank(query, memories_with_scores)
        
        # 截取最终数量
        memories_with_scores = memories_with_scores[:top_k or self.config.retrieval_top_k]
        
        # 解包结果
        memories = [m for m, _ in memories_with_scores]
        scores = [s for _, s in memories_with_scores]
        
        return RetrievalResult(
            memories=memories,
            scores=scores,
            query_embedding=query_embedding
        )
    
    async def _rerank(
        self,
        query: str,
        candidates: List[tuple[MemoryItem, float]]
    ) -> List[tuple[MemoryItem, float]]:
        """
        使用 LLM 进行重排序
        
        这是一个简单的重排序实现，使用 LLM 评估相关性
        """
        if not candidates:
            return []
        
        # 构建重排序 prompt
        memories_text = "\n\n".join([
            f"[{i+1}] {mem.content}"
            for i, (mem, _) in enumerate(candidates)
        ])
        
        prompt = f"""评估以下记忆与查询的相关性。

查询: {query}

候选记忆:
{memories_text}

请对每个记忆的相关性打分（0-10分），格式：
1. 分数: X - 理由
2. 分数: X - 理由
..."""
        
        # 调用 LLM 进行评估
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=self.config.llm_api_key)
            
            response = await client.chat.completions.create(
                model=self.config.llm_model,
                messages=[
                    {"role": "system", "content": "你是一个相关性评估专家。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3
            )
            
            # 解析重排序结果（简化版）
            # 实际应用中应该用更结构化的输出
            reranked = self._parse_rerank_response(
                response.choices[0].message.content,
                candidates
            )
            
            return reranked
            
        except Exception as e:
            # 重排序失败，返回原始顺序
            print(f"Reranking failed: {e}")
            return candidates
    
    def _parse_rerank_response(
        self,
        response: str,
        candidates: List[tuple[MemoryItem, float]]
    ) -> List[tuple[MemoryItem, float]]:
        """解析重排序响应"""
        import re
        
        # 提取分数
        scores = []
        lines = response.strip().split('\n')
        
        for line in lines:
            # 匹配 "1. 分数: 8" 或 "1. Score: 8" 等格式
            match = re.search(r'\d+\.\s*(?:分数|Score)[:\s]*(\d+)', line)
            if match:
                score = int(match.group(1)) / 10.0  # 转换为 0-1
                scores.append(score)
        
        # 如果解析失败，使用原始分数
        if len(scores) != len(candidates):
            return candidates
        
        # 按新分数排序
        reranked = list(zip([m for m, _ in candidates], scores))
        reranked.sort(key=lambda x: x[1], reverse=True)
        
        return reranked
    
    async def retrieve_with_diversity(
        self,
        query: str,
        top_k: int = 5,
        diversity_lambda: float = 0.5
    ) -> RetrievalResult:
        """
        MMR (Maximal Marginal Relevance) 多样性召回
        
        Args:
            query: 查询文本
            top_k: 返回数量
            diversity_lambda: 多样性权重（0=只相关，1=只多样）
        """
        # 先召回更多候选
        initial_k = min(top_k * 3, 20)
        initial_result = await self.retrieve(
            query=query,
            top_k=initial_k,
            apply_threshold=False
        )
        
        if len(initial_result.memories) <= top_k:
            return initial_result
        
        # MMR 选择
        selected = []
        selected_embeddings = []
        candidates = list(zip(initial_result.memories, initial_result.scores))
        
        while len(selected) < top_k and candidates:
            if not selected:
                # 第一个选择相关性最高的
                best = max(candidates, key=lambda x: x[1])
            else:
                # 计算 MMR 分数
                def mmr_score(item):
                    mem, relevance = item
                    # 与已选记忆的相似度
                    max_sim = 0
                    for sel_mem in selected:
                        sim = self._cosine_similarity(
                            mem.embedding or [],
                            sel_mem.embedding or []
                        )
                        max_sim = max(max_sim, sim)
                    
                    # MMR = λ * Relevance - (1-λ) * max_sim
                    return diversity_lambda * relevance - (1 - diversity_lambda) * max_sim
                
                best = max(candidates, key=mmr_score)
            
            selected.append(best[0])
            candidates.remove(best)
        
        # 重新获取分数
        selected_scores = [
            next(s for m, s in zip(initial_result.memories, initial_result.scores) if m.id == sel.id)
            for sel in selected
        ]
        
        return RetrievalResult(
            memories=selected,
            scores=selected_scores,
            query_embedding=initial_result.query_embedding
        )
    
    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        """计算余弦相似度"""
        if not a or not b:
            return 0.0
        
        import numpy as np
        a_vec = np.array(a)
        b_vec = np.array(b)
        
        norm_a = np.linalg.norm(a_vec)
        norm_b = np.linalg.norm(b_vec)
        
        if norm_a == 0 or norm_b == 0:
            return 0.0
        
        return float(np.dot(a_vec, b_vec) / (norm_a * norm_b))

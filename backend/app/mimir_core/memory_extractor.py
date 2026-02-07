"""
Memory Extractor - 记忆提取器

使用 LLM 从对话中提取结构化记忆
"""

import os
import json
import uuid
from typing import List, Optional
from datetime import datetime

from openai import AsyncOpenAI
import anthropic
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from . import MemoryItem, ExtractionResult, MimirConfig


DEFAULT_EXTRACTION_PROMPT = """你是一个专门提取对话记忆的AI助手。

你的任务是从对话中提取关键信息作为"记忆"。这些记忆将用于帮助AI助手在未来更好地理解用户。

记忆类型：
- fact: 事实性信息（用户的偏好、身份、经历等）
- preference: 用户的喜好和厌恶
- event: 发生的重要事件
- task: 用户的任务或目标
- relationship: 用户提到的人际关系

提取规则：
1. 只提取重要的、对未来对话有帮助的信息
2. 每个记忆应该是自包含的，不需要上下文就能理解
3. 置信度低于0.6的记忆应该被过滤掉
4. 不要提取临时的、无关紧要的信息

输出格式（JSON）：
{
    "memories": [
        {
            "content": "提取的记忆内容",
            "type": "fact|preference|event|task|relationship",
            "confidence": 0.9
        }
    ]
}

当前对话：
说话者: {speaker}
内容: {text}
{context}

请提取记忆（如果没有值得提取的记忆，返回空数组）："""


class MemoryExtractor:
    """记忆提取器"""
    
    def __init__(self, config: MimirConfig):
        self.config = config
        self._openai_client: Optional[AsyncOpenAI] = None
        self._anthropic_client: Optional[anthropic.AsyncAnthropic] = None
    
    def _get_openai_client(self) -> AsyncOpenAI:
        """获取 OpenAI 客户端"""
        if self._openai_client is None:
            self._openai_client = AsyncOpenAI(api_key=self.config.llm_api_key)
        return self._openai_client
    
    def _get_anthropic_client(self) -> anthropic.AsyncAnthropic:
        """获取 Anthropic 客户端"""
        if self._anthropic_client is None:
            self._anthropic_client = anthropic.AsyncAnthropic(api_key=self.config.llm_api_key)
        return self._anthropic_client
    
    async def extract(
        self,
        text: str,
        speaker: str,
        session_id: str,
        turn_id: int,
        context: Optional[str] = None
    ) -> ExtractionResult:
        """
        从对话中提取记忆
        """
        # 构建 prompt
        context_str = f"\n上下文: {context}" if context else ""
        prompt = DEFAULT_EXTRACTION_PROMPT.format(
            speaker=speaker,
            text=text,
            context=context_str
        )
        
        # 调用 LLM
        if self.config.llm_provider == "openai":
            response = await self._extract_openai(prompt)
        elif self.config.llm_provider == "anthropic":
            response = await self._extract_anthropic(prompt)
        elif self.config.llm_provider == "newapi":
            response = await self._extract_newapi(prompt)
        else:
            raise ValueError(f"Unsupported provider: {self.config.llm_provider}")
        
        # 解析结果
        try:
            data = json.loads(response)
            memory_data_list = data.get("memories", [])
        except json.JSONDecodeError:
            # 如果 JSON 解析失败，尝试从文本中提取
            memory_data_list = self._parse_text_response(response)
        
        # 构建 MemoryItem 列表
        memories = []
        for mem_data in memory_data_list:
            confidence = mem_data.get("confidence", 0.5)
            # 过滤低置信度的记忆
            if confidence < self.config.min_confidence:
                continue
            
            memory = MemoryItem(
                id=str(uuid.uuid4()),
                content=mem_data.get("content", ""),
                source=f"{session_id}_turn_{turn_id}",
                session_id=session_id,
                turn_id=turn_id,
                memory_type=mem_data.get("type", "fact"),
                confidence=confidence,
                timestamp=datetime.utcnow(),
                metadata={
                    "speaker": speaker,
                    "original_text": text[:200]  # 保存原始文本片段
                }
            )
            memories.append(memory)
        
        # 限制数量
        memories = memories[:self.config.max_memories_per_turn]
        
        return ExtractionResult(
            memories=memories,
            raw_response=response,
            tokens_used=0  # TODO: 从响应中获取
        )
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    async def _extract_openai(self, prompt: str) -> str:
        """使用 OpenAI 提取"""
        client = self._get_openai_client()

        response = await client.chat.completions.create(
            model=self.config.llm_model,
            messages=[
                {"role": "system", "content": "你是一个专门提取对话记忆的AI助手。只输出JSON格式。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            response_format={"type": "json_object"}
        )

        return response.choices[0].message.content
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    async def _extract_newapi(self, prompt: str) -> str:
        """使用 New API (OpenAI 兼容格式) 提取"""
        # 创建带有自定义 base_url 的客户端
        client = AsyncOpenAI(
            api_key=self.config.llm_api_key,
            base_url=self.config.llm_base_url
        )

        response = await client.chat.completions.create(
            model=self.config.llm_model,
            messages=[
                {"role": "system", "content": "你是一个专门提取对话记忆的AI助手。只输出JSON格式。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=2048
        )

        return response.choices[0].message.content
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    async def _extract_anthropic(self, prompt: str) -> str:
        """使用 Anthropic Claude 提取"""
        client = self._get_anthropic_client()

        response = await client.messages.create(
            model=self.config.llm_model,
            max_tokens=1024,
            system="你是一个专门提取对话记忆的AI助手。只输出JSON格式。",
            messages=[{"role": "user", "content": prompt}]
        )

        content = response.content[0].text

        # Claude 可能不会严格返回 JSON，尝试提取 JSON 部分
        return self._extract_json_from_text(content)
    
    def _extract_json_from_text(self, text: str) -> str:
        """从文本中提取 JSON 部分"""
        import re
        
        # 尝试找到 JSON 代码块
        json_match = re.search(r'```json\n(.*?)\n```', text, re.DOTALL)
        if json_match:
            return json_match.group(1)
        
        # 尝试找到花括号包裹的内容
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            return json_match.group(0)
        
        return text
    
    def _parse_text_response(self, text: str) -> List[dict]:
        """从非 JSON 响应中解析记忆"""
        memories = []
        lines = text.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if line and not line.startswith('-'):
                memories.append({
                    "content": line,
                    "type": "fact",
                    "confidence": 0.7
                })
        
        return memories

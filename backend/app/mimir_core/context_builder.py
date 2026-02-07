"""
Context Builder - 上下文构建器

将召回的记忆组织成适合注入 Prompt 的格式
"""

from typing import List, Optional
import json

from . import MemoryItem, MimirConfig


class ContextBuilder:
    """
    上下文构建器
    
    支持多种格式：
    - bullet:  bullet list
    - xml:     XML 标签格式
    - natural: 自然语言段落
    """
    
    def __init__(self, config: MimirConfig):
        self.config = config
    
    def build(
        self,
        memories: List[MemoryItem],
        max_tokens: Optional[int] = None
    ) -> str:
        """
        构建上下文
        
        Args:
            memories: 要注入的记忆
            max_tokens: 最大token数（粗略估计）
        
        Returns:
            str: 格式化后的上下文
        """
        if not memories:
            return ""
        
        # 按类型分组
        grouped = self._group_by_type(memories)
        
        # 根据格式构建
        if self.config.context_format == "bullet":
            context = self._build_bullet_format(grouped)
        elif self.config.context_format == "xml":
            context = self._build_xml_format(grouped)
        elif self.config.context_format == "natural":
            context = self._build_natural_format(grouped)
        else:
            context = self._build_bullet_format(grouped)
        
        # 截断到最大长度（粗略估计：1 token ≈ 4 chars）
        max_chars = (max_tokens or self.config.max_context_tokens) * 4
        if len(context) > max_chars:
            context = context[:max_chars] + "\n... (truncated)"
        
        return context
    
    def _group_by_type(self, memories: List[MemoryItem]) -> dict:
        """按记忆类型分组"""
        grouped = {
            "fact": [],
            "preference": [],
            "event": [],
            "task": [],
            "relationship": [],
            "other": []
        }
        
        for mem in memories:
            mem_type = mem.memory_type if mem.memory_type in grouped else "other"
            grouped[mem_type].append(mem)
        
        # 过滤空组
        return {k: v for k, v in grouped.items() if v}
    
    def _build_bullet_format(self, grouped: dict) -> str:
        """构建 bullet list 格式"""
        lines = ["## 相关背景信息", ""]
        
        type_names = {
            "fact": "已知信息",
            "preference": "偏好",
            "event": "事件",
            "task": "任务",
            "relationship": "关系",
            "other": "其他"
        }
        
        for mem_type, memories in grouped.items():
            type_name = type_names.get(mem_type, mem_type)
            lines.append(f"### {type_name}")
            
            for mem in memories:
                confidence_marker = ""
                if mem.confidence >= 0.9:
                    confidence_marker = "【确定】"
                elif mem.confidence >= 0.7:
                    confidence_marker = "【可能】"
                
                lines.append(f"- {confidence_marker}{mem.content}")
            
            lines.append("")
        
        return "\n".join(lines)
    
    def _build_xml_format(self, grouped: dict) -> str:
        """构建 XML 格式"""
        lines = ["<relevant_memories>", ""]
        
        for mem_type, memories in grouped.items():
            for mem in memories:
                lines.append(f"  <memory type=\"{mem_type}\" confidence=\"{mem.confidence:.2f}\">")
                lines.append(f"    {self._escape_xml(mem.content)}")
                lines.append("  </memory>")
        
        lines.append("")
        lines.append("</relevant_memories>")
        
        return "\n".join(lines)
    
    def _build_natural_format(self, grouped: dict) -> str:
        """构建自然语言格式"""
        sections = []
        
        type_templates = {
            "fact": "据了解，{content}。",
            "preference": "用户{content}。",
            "event": "之前{content}。",
            "task": "用户需要{content}。",
            "relationship": "{content}。",
            "other": "{content}。"
        }
        
        for mem_type, memories in grouped.items():
            template = type_templates.get(mem_type, "{content}。")
            
            for mem in memories:
                # 去除句尾标点，避免重复
                content = mem.content.rstrip("。.!！?？")
                sentence = template.format(content=content)
                sections.append(sentence)
        
        if not sections:
            return ""
        
        return "相关背景：" + "".join(sections)
    
    def _escape_xml(self, text: str) -> str:
        """转义 XML 特殊字符"""
        return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    
    def build_with_metadata(
        self,
        memories: List[MemoryItem],
        include_source: bool = False
    ) -> str:
        """
        构建带元数据的上下文（用于调试）
        """
        lines = ["## 相关背景信息（调试模式）", ""]
        
        for i, mem in enumerate(memories, 1):
            lines.append(f"{i}. {mem.content}")
            lines.append(f"   [类型: {mem.memory_type}, 置信度: {mem.confidence:.2f}]")
            
            if include_source:
                lines.append(f"   [来源: {mem.source}]")
            
            lines.append("")
        
        return "\n".join(lines)

"""
Mimir Test Runner - 真正的测试运行器

使用真实的 Mimir 记忆层进行测试
"""

import asyncio
import os
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List, Dict, Any, Optional

from app.database import SessionLocal
from app import models, schemas

# 导入 Mimir 核心
from app.mimir_core import create_mimir_from_config, MimirMemoryLayer

# 全局取消标志字典
_cancellation_flags = {}


def _check_cancellation(test_run_id: int) -> bool:
    """检查测试是否被取消"""
    return _cancellation_flags.get(test_run_id, False)


def cancel_test_run(test_run_id: int):
    """设置测试运行的取消标志"""
    _cancellation_flags[test_run_id] = True
    print(f"[TestRun {test_run_id}] Cancellation flag set")


async def run_mimir_test(test_run_id: int):
    """
    使用真实的 Mimir 记忆层运行测试

    测试流程：
    1. 加载 Mimir 版本配置
    2. 初始化 Mimir 实例
    3. 遍历对话，提取记忆
    4. 测试 QA，评估召回质量
    5. 计算并保存指标
    """
    db: Optional[Session] = None
    mimir: Optional[MimirMemoryLayer] = None

    try:
        db = SessionLocal()

        # 获取测试运行记录
        run = db.query(models.TestRun).filter(models.TestRun.id == test_run_id).first()
        if not run:
            print(f"[TestRun {test_run_id}] Not found")
            return

        # 获取版本配置
        version = run.version
        if not version or not version.config:
            print(f"[TestRun {test_run_id}] No version config found")
            run.status = "failed"
            db.commit()
            return

        # 检查 API key
        config_dict = version.config
        if not _has_valid_api_keys(config_dict):
            print(f"[TestRun {test_run_id}] Missing API keys")
            run.status = "failed"
            db.commit()
            return

        # 更新状态为运行中
        run.status = "running"
        db.commit()
        print(f"[TestRun {test_run_id}] Started with version: {version.name}")

        # 初始化 Mimir
        try:
            mimir = create_mimir_from_config(config_dict)
            print(f"[TestRun {test_run_id}] Mimir initialized")
        except Exception as e:
            print(f"[TestRun {test_run_id}] Failed to initialize Mimir: {e}")
            run.status = "failed"
            db.commit()
            return
        
        # 获取场景数据
        scenario = run.scenario
        conversation = scenario.conversation_data.get('conversation', {})
        qa_pairs = scenario.qa_pairs or []
        
        # 提取会话数据
        sessions = _extract_sessions(conversation)
        print(f"[TestRun {test_run_id}] Found {len(sessions)} sessions")
        
        # Phase 1: 记忆提取
        all_extracted_memories = []
        total_turns = 0
        
        for session_num, turns in sessions:
            for turn_idx, turn in enumerate(turns):
                # 检查是否被取消
                if _check_cancellation(test_run_id):
                    print(f"[TestRun {test_run_id}] Cancelled during extraction phase")
                    run.status = "cancelled"
                    db.commit()
                    return

                try:
                    # 调用真实的 Mimir 提取记忆
                    extraction_result = await mimir.extract_memories(
                        text=turn.get('text', ''),
                        speaker=turn.get('speaker', ''),
                        session_id=f"session_{session_num}",
                        turn_id=turn_idx,
                        context=_build_turn_context(turns, turn_idx)
                    )
                    
                    # 存储记忆到 Mimir
                    if extraction_result.memories:
                        await mimir.store_memories(extraction_result.memories)
                        all_extracted_memories.extend(extraction_result.memories)
                    
                    # 记录提取事件
                    extraction_record = models.MemoryExtraction(
                        test_run_id=test_run_id,
                        session_index=session_num,
                        turn_index=turn_idx,
                        extracted_memories=[
                            {
                                "id": mem.id,
                                "content": mem.content,
                                "type": mem.memory_type,
                                "confidence": mem.confidence
                            }
                            for mem in extraction_result.memories
                        ]
                    )
                    db.add(extraction_record)
                    total_turns += 1
                    
                    # 每 5 轮提交一次
                    if total_turns % 5 == 0:
                        db.commit()
                        print(f"[TestRun {test_run_id}] Processed {total_turns} turns, extracted {len(all_extracted_memories)} memories")
                    
                    # 小延迟避免 API 限流
                    await asyncio.sleep(0.5)
                    
                except Exception as e:
                    print(f"[TestRun {test_run_id}] Error extracting turn {turn_idx} in session {session_num}: {e}")
                    continue
        
        db.commit()
        print(f"[TestRun {test_run_id}] Extraction complete: {len(all_extracted_memories)} total memories")
        
        # Phase 2: 上下文注入测试
        injection_results = []
        
        if qa_pairs:
            print(f"[TestRun {test_run_id}] Testing {len(qa_pairs)} QA pairs")
            
            for qa in qa_pairs:
                # 检查是否被取消
                if _check_cancellation(test_run_id):
                    print(f"[TestRun {test_run_id}] Cancelled during QA testing phase")
                    run.status = "cancelled"
                    db.commit()
                    return

                try:
                    query = qa.get('question', '')
                    answer = qa.get('answer', '')
                    evidence = qa.get('evidence', [])
                    
                    # 调用真实的 Mimir 召回记忆
                    retrieval_result = await mimir.retrieve_memories(
                        query=query,
                        top_k=config_dict.get('retrieval', {}).get('top_k', 5)
                    )
                    
                    # 计算指标
                    ground_truth = _extract_ground_truth(qa)
                    recall, precision = calculate_metrics(
                        retrieval_result.memories,
                        ground_truth
                    )
                    
                    # 构建上下文（用于展示）
                    context = mimir.build_context(retrieval_result.memories)
                    
                    # 记录注入事件
                    injection_record = models.ContextInjection(
                        test_run_id=test_run_id,
                        query=query,
                        injected_memories=[
                            {
                                "id": mem.id,
                                "content": mem.content,
                                "type": mem.memory_type,
                                "score": score
                            }
                            for mem, score in zip(retrieval_result.memories, retrieval_result.scores)
                        ],
                        relevant_memories=[{
                            "evidence": evidence,
                            "answer": answer,
                            "ground_truth": ground_truth
                        }],
                        recall_score=recall,
                        precision_score=precision,
                        context_preview=context[:500] if context else None
                    )
                    db.add(injection_record)
                    injection_results.append((recall, precision))
                    
                    await asyncio.sleep(0.05)  # 小延迟
                    
                except Exception as e:
                    print(f"[TestRun {test_run_id}] Error processing QA: {e}")
                    continue
            
            db.commit()
        
        # Phase 3: 计算并保存聚合指标
        save_real_metrics(db, test_run_id, all_extracted_memories, injection_results, total_turns)
        
        # 标记完成
        run.status = "completed"
        run.completed_at = datetime.utcnow()
        db.commit()
        print(f"[TestRun {test_run_id}] Completed successfully")
        
    except Exception as e:
        print(f"[TestRun {test_run_id}] Fatal error: {e}")
        import traceback
        traceback.print_exc()

        if db:
            run = db.query(models.TestRun).filter(models.TestRun.id == test_run_id).first()
            if run:
                run.status = "failed"
                run.completed_at = datetime.utcnow()
                db.commit()

    finally:
        # 清理取消标志
        _cancellation_flags.pop(test_run_id, None)

        if mimir:
            await mimir.close()
        if db:
            db.close()


def _has_valid_api_keys(config: dict) -> bool:
    """检查配置中是否有有效的 API key"""
    llm_config = config.get('llm', {})
    embedding_config = config.get('embedding', {})
    
    llm_key = llm_config.get('api_key', '')
    embedding_key = embedding_config.get('api_key', '')
    
    # 如果没有提供，尝试从环境变量获取
    if not llm_key:
        llm_key = os.getenv('OPENAI_API_KEY', '') or os.getenv('ANTHROPIC_API_KEY', '')
    if not embedding_key:
        embedding_key = os.getenv('OPENAI_API_KEY', '')
    
    return bool(llm_key and embedding_key)


def _extract_sessions(conversation: dict) -> List[tuple]:
    """从对话数据中提取会话列表"""
    sessions = []
    
    for key, value in conversation.items():
        if key.startswith('session_') and isinstance(value, list):
            # 排除元数据字段
            if not any(key.endswith(suffix) for suffix in ['_date_time', '_observation', '_summary']):
                try:
                    session_num = int(key.replace('session_', ''))
                    sessions.append((session_num, value))
                except ValueError:
                    continue
    
    sessions.sort(key=lambda x: x[0])
    return sessions


def _build_turn_context(turns: list, current_idx: int) -> str:
    """构建当前轮次的上下文"""
    # 取前3轮作为上下文
    start_idx = max(0, current_idx - 3)
    context_turns = turns[start_idx:current_idx]
    
    context_lines = []
    for turn in context_turns:
        speaker = turn.get('speaker', 'Unknown')
        text = turn.get('text', '')
        context_lines.append(f"{speaker}: {text[:100]}")
    
    return "\n".join(context_lines)


def _extract_ground_truth(qa: dict) -> List[str]:
    """从 QA 中提取 ground truth 记忆"""
    evidence = qa.get('evidence', [])
    if isinstance(evidence, list):
        return [str(e) for e in evidence]
    return [str(evidence)]


def calculate_similarity(text1: str, text2: str) -> float:
    """
    Calculate semantic similarity between two texts using Jaccard similarity.

    Args:
        text1: First text string
        text2: Second text string

    Returns:
        Similarity score between 0.0 and 1.0
    """
    if not text1 or not text2:
        return 0.0

    # Normalize and tokenize
    words1 = set(text1.lower().split())
    words2 = set(text2.lower().split())

    # Remove very short words (likely noise)
    words1 = {w for w in words1 if len(w) > 2}
    words2 = {w for w in words2 if len(w) > 2}

    if not words1 or not words2:
        return 0.0

    # Calculate Jaccard similarity: intersection / union
    intersection = len(words1 & words2)
    union = len(words1 | words2)

    return intersection / union if union > 0 else 0.0


def calculate_metrics(
    retrieved_memories: List[Any],
    ground_truth: List[str]
) -> tuple:
    """
    Calculate recall and precision using semantic similarity matching.

    Args:
        retrieved_memories: List of retrieved memory objects
        ground_truth: List of ground truth memory strings

    Returns:
        Tuple of (recall, precision) scores
    """
    if not ground_truth:
        return 0.0, 0.0

    if not retrieved_memories:
        return 0.0, 0.0

    # Similarity threshold for considering a match
    SIMILARITY_THRESHOLD = 0.6

    # Extract retrieved memory contents
    retrieved_contents = [mem.content for mem in retrieved_memories]

    # Calculate recall: how many ground truth memories were successfully retrieved
    recalled_count = 0
    for truth in ground_truth:
        # Check if any retrieved memory is similar enough to this ground truth
        for content in retrieved_contents:
            similarity = calculate_similarity(truth, content)
            if similarity >= SIMILARITY_THRESHOLD:
                recalled_count += 1
                break

    recall = recalled_count / len(ground_truth)

    # Calculate precision: how many retrieved memories are relevant
    relevant_count = 0
    for content in retrieved_contents:
        # Check if this retrieved memory matches any ground truth
        for truth in ground_truth:
            similarity = calculate_similarity(content, truth)
            if similarity >= SIMILARITY_THRESHOLD:
                relevant_count += 1
                break

    precision = relevant_count / len(retrieved_contents) if retrieved_contents else 0.0

    return recall, precision


def save_real_metrics(
    db: Session,
    run_id: int,
    extracted_memories: list,
    injection_results: list,
    total_turns: int
):
    """保存真实的测试指标"""
    
    # 1. 提取数量
    extraction_count = models.TestMetric(
        test_run_id=run_id,
        metric_type="extraction_count",
        value=len(extracted_memories),
        details={"total_turns": total_turns}
    )
    db.add(extraction_count)
    
    # 2. 平均置信度
    if extracted_memories:
        avg_confidence = sum(mem.confidence for mem in extracted_memories) / len(extracted_memories)
        confidence_metric = models.TestMetric(
            test_run_id=run_id,
            metric_type="avg_confidence",
            value=avg_confidence,
            details={"memory_count": len(extracted_memories)}
        )
        db.add(confidence_metric)
    
    # 3. 记忆类型分布
    type_counts = {}
    for mem in extracted_memories:
        mem_type = mem.memory_type
        type_counts[mem_type] = type_counts.get(mem_type, 0) + 1
    
    if type_counts:
        type_distribution = models.TestMetric(
            test_run_id=run_id,
            metric_type="type_distribution",
            value=0,  # 这个指标主要是看 details
            details=type_counts
        )
        db.add(type_distribution)
    
    # 4. 注入指标 (与 metrics API 命名保持一致)
    if injection_results:
        avg_recall = sum(r for r, _ in injection_results) / len(injection_results)
        avg_precision = sum(p for _, p in injection_results) / len(injection_results)
        
        # extraction_recall: 记忆提取的召回率
        recall_metric = models.TestMetric(
            test_run_id=run_id,
            metric_type="extraction_recall",
            value=avg_recall,
            details={"qa_count": len(injection_results)}
        )
        db.add(recall_metric)
        
        # extraction_precision: 记忆提取的精确率
        precision_metric = models.TestMetric(
            test_run_id=run_id,
            metric_type="extraction_precision",
            value=avg_precision,
            details={"qa_count": len(injection_results)}
        )
        db.add(precision_metric)
        
        # injection_accuracy: 综合 F1 作为注入准确率
        if avg_recall + avg_precision > 0:
            f1 = 2 * (avg_recall * avg_precision) / (avg_recall + avg_precision)
            f1_metric = models.TestMetric(
                test_run_id=run_id,
                metric_type="injection_accuracy",
                value=f1,
                details={}
            )
            db.add(f1_metric)
    
    db.commit()

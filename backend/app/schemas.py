"""
Pydantic Schemas
"""
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime


# MimirVersion schemas
class MimirVersionBase(BaseModel):
    name: str
    description: Optional[str] = None
    config: Dict[str, Any]


class MimirVersionCreate(MimirVersionBase):
    pass


class MimirVersion(MimirVersionBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


# TestScenario schemas
class TestScenarioBase(BaseModel):
    locomo_id: str
    name: str
    description: Optional[str] = None


class TestScenarioCreate(TestScenarioBase):
    conversation_data: Dict[str, Any]
    qa_pairs: List[Dict[str, Any]]
    event_summaries: Optional[List[Dict[str, Any]]] = None
    turn_count: int
    session_count: int


class TestScenario(TestScenarioBase):
    id: int
    turn_count: int
    session_count: int
    
    class Config:
        from_attributes = True


class TestScenarioDetail(TestScenario):
    conversation_data: Dict[str, Any]
    qa_pairs: List[Dict[str, Any]]


# TestRun schemas
class TestRunBase(BaseModel):
    version_id: int
    scenario_id: int
    config: Optional[Dict[str, Any]] = None


class TestRunCreate(TestRunBase):
    pass


class TestRun(TestRunBase):
    id: int
    status: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class TestRunDetail(TestRun):
    version: MimirVersion
    scenario: TestScenario


# MemoryExtraction schemas
class MemoryExtractionBase(BaseModel):
    turn_index: int
    session_index: int
    extracted_memories: List[Dict[str, Any]]


class MemoryExtractionCreate(MemoryExtractionBase):
    test_run_id: int


class MemoryExtraction(MemoryExtractionBase):
    id: int
    timestamp: datetime
    
    class Config:
        from_attributes = True


# ContextInjection schemas
class ContextInjectionBase(BaseModel):
    query: str
    injected_memories: List[Dict[str, Any]]
    relevant_memories: Optional[List[Dict[str, Any]]] = None
    recall_score: Optional[float] = None
    precision_score: Optional[float] = None


class ContextInjectionCreate(ContextInjectionBase):
    test_run_id: int


class ContextInjection(ContextInjectionBase):
    id: int
    timestamp: datetime
    
    class Config:
        from_attributes = True


# TestMetric schemas
class TestMetricBase(BaseModel):
    metric_type: str
    value: float
    details: Optional[Dict[str, Any]] = None


class TestMetricCreate(TestMetricBase):
    test_run_id: int


class TestMetric(TestMetricBase):
    id: int
    
    class Config:
        from_attributes = True


# Aggregated metrics for dashboard
class DashboardMetrics(BaseModel):
    total_test_runs: int
    completed_test_runs: int
    average_recall: Optional[float] = None
    average_precision: Optional[float] = None
    version_comparison: List[Dict[str, Any]]

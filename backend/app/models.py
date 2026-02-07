"""
SQLAlchemy Models
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base


class MimirVersion(Base):
    """Different versions/configurations of Mimir memory layer"""
    __tablename__ = "mimir_versions"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    description = Column(Text)
    config = Column(JSON)  # Mimir configuration parameters
    created_at = Column(DateTime, default=datetime.utcnow)
    
    test_runs = relationship("TestRun", back_populates="version")


class TestScenario(Base):
    """LoCoMo test scenarios"""
    __tablename__ = "test_scenarios"
    
    id = Column(Integer, primary_key=True, index=True)
    locomo_id = Column(String, index=True)  # Original LoCoMo conversation ID
    name = Column(String)
    description = Column(Text)
    conversation_data = Column(JSON)  # Full LoCoMo conversation
    qa_pairs = Column(JSON)  # Question-answer pairs for testing
    event_summaries = Column(JSON)
    turn_count = Column(Integer)
    session_count = Column(Integer)
    
    test_runs = relationship("TestRun", back_populates="scenario")


class TestRun(Base):
    """Individual test execution"""
    __tablename__ = "test_runs"
    
    id = Column(Integer, primary_key=True, index=True)
    version_id = Column(Integer, ForeignKey("mimir_versions.id"))
    scenario_id = Column(Integer, ForeignKey("test_scenarios.id"))
    status = Column(String, default="pending")  # pending, running, completed, failed
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    config = Column(JSON)  # Test configuration
    
    version = relationship("MimirVersion", back_populates="test_runs")
    scenario = relationship("TestScenario", back_populates="test_runs")
    extractions = relationship("MemoryExtraction", back_populates="test_run")
    injections = relationship("ContextInjection", back_populates="test_run")
    metrics = relationship("TestMetric", back_populates="test_run")


class MemoryExtraction(Base):
    """Memory extraction events during testing"""
    __tablename__ = "memory_extractions"
    
    id = Column(Integer, primary_key=True, index=True)
    test_run_id = Column(Integer, ForeignKey("test_runs.id"))
    turn_index = Column(Integer)
    session_index = Column(Integer)
    extracted_memories = Column(JSON)  # List of extracted memory items
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    test_run = relationship("TestRun", back_populates="extractions")


class ContextInjection(Base):
    """Context injection events for queries"""
    __tablename__ = "context_injections"
    
    id = Column(Integer, primary_key=True, index=True)
    test_run_id = Column(Integer, ForeignKey("test_runs.id"))
    query = Column(Text)
    injected_memories = Column(JSON)
    relevant_memories = Column(JSON)  # Ground truth relevant memories
    recall_score = Column(Float, nullable=True)
    precision_score = Column(Float, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    test_run = relationship("TestRun", back_populates="injections")


class TestMetric(Base):
    """Aggregated metrics for a test run"""
    __tablename__ = "test_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    test_run_id = Column(Integer, ForeignKey("test_runs.id"))
    metric_type = Column(String)  # extraction_recall, extraction_precision, injection_accuracy, etc.
    value = Column(Float)
    details = Column(JSON, nullable=True)
    
    test_run = relationship("TestRun", back_populates="metrics")

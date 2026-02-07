"""
Metrics API
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional

from app.database import get_db
from app import models

router = APIRouter()


@router.get("/dashboard")
def get_dashboard_metrics(db: Session = Depends(get_db)):
    """Get aggregated metrics for dashboard"""
    # Total runs
    total_runs = db.query(models.TestRun).count()
    completed_runs = db.query(models.TestRun).filter(
        models.TestRun.status == "completed"
    ).count()
    
    # Average metrics
    avg_metrics = db.query(
        models.TestMetric.metric_type,
        func.avg(models.TestMetric.value).label("avg_value")
    ).group_by(models.TestMetric.metric_type).all()
    
    metrics_dict = {m.metric_type: round(m.avg_value, 4) for m in avg_metrics}
    
    # Version comparison
    version_stats = db.query(
        models.MimirVersion.id,
        models.MimirVersion.name,
        func.count(models.TestRun.id).label("run_count"),
        func.avg(models.TestMetric.value).label("avg_metric")
    ).join(
        models.TestRun, models.MimirVersion.id == models.TestRun.version_id
    ).join(
        models.TestMetric, models.TestRun.id == models.TestMetric.test_run_id
    ).filter(
        models.TestMetric.metric_type == "extraction_recall"
    ).group_by(models.MimirVersion.id).all()
    
    version_comparison = [
        {
            "version_id": v.id,
            "version_name": v.name,
            "run_count": v.run_count,
            "avg_recall": round(v.avg_metric, 4) if v.avg_metric else None
        }
        for v in version_stats
    ]
    
    return {
        "total_test_runs": total_runs,
        "completed_test_runs": completed_runs,
        "average_recall": metrics_dict.get("extraction_recall"),
        "average_precision": metrics_dict.get("extraction_precision"),
        "average_injection_accuracy": metrics_dict.get("injection_accuracy"),
        "version_comparison": version_comparison
    }


@router.get("/runs/{run_id}")
def get_run_metrics(run_id: int, db: Session = Depends(get_db)):
    """Get all metrics for a specific test run"""
    run = db.query(models.TestRun).filter(models.TestRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Test run not found")
    
    metrics = db.query(models.TestMetric).filter(
        models.TestMetric.test_run_id == run_id
    ).all()
    
    return {
        "run_id": run_id,
        "status": run.status,
        "metrics": [
            {
                "type": m.metric_type,
                "value": m.value,
                "details": m.details
            }
            for m in metrics
        ]
    }


@router.get("/comparison")
def compare_versions(
    version_ids: Optional[str] = None,
    metric_type: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Compare metrics across versions"""
    query = db.query(
        models.MimirVersion.id.label("version_id"),
        models.MimirVersion.name.label("version_name"),
        models.TestMetric.metric_type,
        func.avg(models.TestMetric.value).label("avg_value"),
        func.count(models.TestRun.id).label("run_count")
    ).join(
        models.TestRun, models.MimirVersion.id == models.TestRun.version_id
    ).join(
        models.TestMetric, models.TestRun.id == models.TestMetric.test_run_id
    ).filter(
        models.TestRun.status == "completed"
    )
    
    if version_ids:
        ids = [int(i) for i in version_ids.split(",")]
        query = query.filter(models.MimirVersion.id.in_(ids))
    
    if metric_type:
        query = query.filter(models.TestMetric.metric_type == metric_type)
    
    results = query.group_by(
        models.MimirVersion.id,
        models.TestMetric.metric_type
    ).all()
    
    comparison = {}
    for r in results:
        if r.version_id not in comparison:
            comparison[r.version_id] = {
                "version_id": r.version_id,
                "version_name": r.version_name,
                "run_count": r.run_count,
                "metrics": {}
            }
        comparison[r.version_id]["metrics"][r.metric_type] = round(r.avg_value, 4)
    
    return list(comparison.values())

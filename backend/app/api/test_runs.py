"""
Test Runs API
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.database import get_db
from app import models, schemas
from app.services.test_runner import run_mimir_test, cancel_test_run as trigger_cancellation

router = APIRouter()


@router.get("/", response_model=List[schemas.TestRun])
def list_test_runs(
    version_id: Optional[int] = None,
    scenario_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List test runs with optional filters"""
    query = db.query(models.TestRun)
    
    if version_id:
        query = query.filter(models.TestRun.version_id == version_id)
    if scenario_id:
        query = query.filter(models.TestRun.scenario_id == scenario_id)
    if status:
        query = query.filter(models.TestRun.status == status)
    
    return query.order_by(models.TestRun.started_at.desc()).all()


@router.get("/{run_id}", response_model=schemas.TestRunDetail)
def get_test_run(run_id: int, db: Session = Depends(get_db)):
    """Get test run details"""
    run = db.query(models.TestRun).filter(models.TestRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Test run not found")
    return run


@router.get("/{run_id}/extractions")
def get_run_extractions(run_id: int, db: Session = Depends(get_db)):
    """Get memory extraction events for a test run"""
    run = db.query(models.TestRun).filter(models.TestRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Test run not found")
    return run.extractions


@router.get("/{run_id}/injections")
def get_run_injections(run_id: int, db: Session = Depends(get_db)):
    """Get context injection events for a test run"""
    run = db.query(models.TestRun).filter(models.TestRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Test run not found")
    return run.injections


@router.post("/", response_model=schemas.TestRun)
def create_test_run(
    test_run: schemas.TestRunCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Create and start a new test run"""
    # Validate version and scenario exist
    version = db.query(models.MimirVersion).filter(
        models.MimirVersion.id == test_run.version_id
    ).first()
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    
    scenario = db.query(models.TestScenario).filter(
        models.TestScenario.id == test_run.scenario_id
    ).first()
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")
    
    db_run = models.TestRun(
        version_id=test_run.version_id,
        scenario_id=test_run.scenario_id,
        config=test_run.config or {},
        status="pending"
    )
    db.add(db_run)
    db.commit()
    db.refresh(db_run)
    
    # Run test in background
    background_tasks.add_task(run_mimir_test, db_run.id)
    
    return db_run


@router.post("/{run_id}/cancel")
def cancel_test_run(run_id: int, db: Session = Depends(get_db)):
    """Cancel a running test"""
    run = db.query(models.TestRun).filter(models.TestRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Test run not found")

    if run.status not in ["pending", "running"]:
        raise HTTPException(status_code=400, detail="Test run cannot be cancelled")

    run.status = "cancelled"
    run.completed_at = datetime.utcnow()
    db.commit()

    # Trigger cancellation in the test runner
    trigger_cancellation(run_id)

    return {"message": "Test run cancelled"}


@router.delete("/{run_id}")
def delete_test_run(run_id: int, db: Session = Depends(get_db)):
    """Delete a test run and its data"""
    run = db.query(models.TestRun).filter(models.TestRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Test run not found")
    
    db.delete(run)
    db.commit()
    return {"message": "Test run deleted"}

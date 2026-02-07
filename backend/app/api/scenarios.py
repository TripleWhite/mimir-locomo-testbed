"""
Test Scenarios API
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import json

from app.database import get_db
from app import models, schemas
from app.services.locomo_loader import load_locomo_data

router = APIRouter()


@router.get("/", response_model=List[schemas.TestScenario])
def list_scenarios(db: Session = Depends(get_db)):
    """List all test scenarios"""
    return db.query(models.TestScenario).all()


@router.get("/{scenario_id}", response_model=schemas.TestScenarioDetail)
def get_scenario(scenario_id: int, db: Session = Depends(get_db)):
    """Get detailed scenario info"""
    scenario = db.query(models.TestScenario).filter(
        models.TestScenario.id == scenario_id
    ).first()
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")
    return scenario


@router.post("/import-locomo")
def import_locomo_scenarios(db: Session = Depends(get_db)):
    """Import scenarios from LoCoMo dataset"""
    data = load_locomo_data()
    
    imported = 0
    for conv in data:
        # Check if already exists
        existing = db.query(models.TestScenario).filter(
            models.TestScenario.locomo_id == conv['sample_id']
        ).first()
        if existing:
            continue
        
        # Extract QA pairs
        qa_pairs = conv.get('qa', [])
        
        # Extract event summaries
        event_summaries = conv.get('event_summary', [])
        
        # Count turns and sessions
        conversation = conv.get('conversation', {})
        session_count = sum(1 for k in conversation if k.startswith('session_') and not k.endswith('_date_time'))
        turn_count = 0
        for k, v in conversation.items():
            if k.startswith('session_') and isinstance(v, list):
                turn_count += len(v)
        
        scenario = models.TestScenario(
            locomo_id=conv['sample_id'],
            name=f"LoCoMo-{conv['sample_id']}",
            description=f"LoCoMo conversation with {session_count} sessions, {turn_count} turns",
            conversation_data=conv,
            qa_pairs=qa_pairs,
            event_summaries=event_summaries,
            turn_count=turn_count,
            session_count=session_count
        )
        db.add(scenario)
        imported += 1
    
    db.commit()
    return {"imported": imported, "message": f"Imported {imported} scenarios from LoCoMo"}


@router.delete("/{scenario_id}")
def delete_scenario(scenario_id: int, db: Session = Depends(get_db)):
    """Delete a scenario"""
    scenario = db.query(models.TestScenario).filter(
        models.TestScenario.id == scenario_id
    ).first()
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")
    
    db.delete(scenario)
    db.commit()
    return {"message": "Scenario deleted"}

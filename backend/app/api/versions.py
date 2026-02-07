"""
Mimir Versions API
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app import models, schemas

router = APIRouter()


@router.get("/", response_model=List[schemas.MimirVersion])
def list_versions(db: Session = Depends(get_db)):
    """List all Mimir versions"""
    return db.query(models.MimirVersion).all()


@router.get("/{version_id}", response_model=schemas.MimirVersion)
def get_version(version_id: int, db: Session = Depends(get_db)):
    """Get version details"""
    version = db.query(models.MimirVersion).filter(
        models.MimirVersion.id == version_id
    ).first()
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    return version


@router.post("/", response_model=schemas.MimirVersion)
def create_version(version: schemas.MimirVersionCreate, db: Session = Depends(get_db)):
    """Create a new Mimir version configuration"""
    db_version = models.MimirVersion(**version.model_dump())
    db.add(db_version)
    db.commit()
    db.refresh(db_version)
    return db_version


@router.put("/{version_id}", response_model=schemas.MimirVersion)
def update_version(version_id: int, version: schemas.MimirVersionCreate, db: Session = Depends(get_db)):
    """Update a version"""
    db_version = db.query(models.MimirVersion).filter(
        models.MimirVersion.id == version_id
    ).first()
    if not db_version:
        raise HTTPException(status_code=404, detail="Version not found")
    
    for key, value in version.model_dump().items():
        setattr(db_version, key, value)
    
    db.commit()
    db.refresh(db_version)
    return db_version


@router.delete("/{version_id}")
def delete_version(version_id: int, db: Session = Depends(get_db)):
    """Delete a version"""
    version = db.query(models.MimirVersion).filter(
        models.MimirVersion.id == version_id
    ).first()
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    
    db.delete(version)
    db.commit()
    return {"message": "Version deleted"}

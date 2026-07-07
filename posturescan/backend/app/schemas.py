"""Schemas Pydantic de entrada/saída da API."""
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class PatientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    birth_date: str | None = None
    sex: str | None = None
    notes: str | None = None


class PatientOut(PatientCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class ExamCreate(BaseModel):
    patient_id: int
    clinical_notes: str | None = None


class PhotoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    view: str
    file_path: str
    annotated_path: str | None
    error: str | None
    metrics: dict[str, Any] | None = None


class ExamOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    status: str
    clinical_notes: str | None
    report_path: str | None
    created_at: datetime
    analyzed_at: datetime | None
    patient: PatientOut
    photos: list[PhotoOut]


class GuidelinesOut(BaseModel):
    guidelines: list[str]
    views: list[str]
    view_labels: dict[str, str]

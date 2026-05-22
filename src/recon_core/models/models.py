from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Any, Dict
from enum import Enum

class FieldStatus(str, Enum):
    SUCCESS = "SUCCESS"
    CONFLICT = "CONFLICT"
    NOT_DETERMINED = "NOT_DETERMINED"

class RecordStatus(str, Enum):
    DETERMINED = "DETERMINED"
    NOT_DETERMINED = "NOT_DETERMINED"

class Provenance(BaseModel):
    model_config = ConfigDict(frozen=True)

    source_name: str
    raw_value: Any
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    parsing_rule_applied: str

class TargetFields(BaseModel):
    coverage_active: Optional[bool] = None
    copay: Optional[float] = None
    deductible_remaining: Optional[float] = None
    visit_limit: Optional[int] = None
    prior_auth_required: Optional[bool] = None

class ReconciliationResult(BaseModel):
    result: TargetFields = Field(default_factory=TargetFields)
    per_field_confidence: Dict[str, float] = Field(default_factory=dict)
    provenance: Dict[str, List[str]] = Field(default_factory=dict)
    status: RecordStatus = RecordStatus.NOT_DETERMINED

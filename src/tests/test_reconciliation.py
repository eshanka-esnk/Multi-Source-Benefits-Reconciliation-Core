import pytest
from recon_core.models.models import RecordStatus
from recon_core.core.engine import ReconciliationEngine

@pytest.fixture
def engine():
    return ReconciliationEngine()

def test_reconcile_empty_sources_enforces_failure_honesty(engine):
    """If all sources fail, should return NOT_DETERMINED"""
    sources = {"EDI": {}, "Portal": {}}
    result = engine.reconcile(sources)
    
    assert result.status == RecordStatus.NOT_DETERMINED
    assert result.result.coverage_active is None
    assert len(result.provenance["coverage_active"]) == 0

def test_reconcile_critical_field_missing_flips_record_status(engine):
    """If coverage_active is missing, should return NOT_DETERMINED"""
    sources = {
        "EDI": {"deductible_remaining": 100.0} 
    }
    result = engine.reconcile(sources)
    
    assert result.status == RecordStatus.NOT_DETERMINED
    assert result.result.deductible_remaining is None

def test_reconcile_agreement_increases_confidence(engine):
    """If sources agree, confidence score should  increase and return DETERMINED"""
    sources = {
        "EDI": {"coverage_active": True},       # weight 0.9
        "Portal": {"coverage_active": True}     # weight 0.7
    }
    result = engine.reconcile(sources)
    assert result.status == RecordStatus.DETERMINED
    
    assert result.result.coverage_active is True
    assert result.provenance["coverage_active"] == ["EDI", "Portal"]
    # Probability combination: 1.0 - (0.1 * 0.3) = 0.97
    assert result.per_field_confidence["coverage_active"] == pytest.approx(0.97)

def test_reconcile_conflict_chooses_highest_weight_and_penalizes(engine):
    """If sources disagree, it will choose the highest weight and also apply a penalty but still return DETERMINED"""
    sources = {
        "EDI": {"coverage_active": True, "copay": 20.0},       
        "Portal": {"coverage_active": True, "copay": 50.0}
    }
    result = engine.reconcile(sources)
    
    assert result.status == RecordStatus.DETERMINED
    assert result.result.copay == 20.0 # EDI wins because 0.9 > 0.7
    assert result.provenance["copay"] == ["EDI"]  # Only EDI in provenance since it's the winner
    # Penalty: 0.9 - (0.2 * 1 conflict) = 0.7
    assert result.per_field_confidence["copay"] == pytest.approx(0.7)

def test_reconcile_multi_conflict_floor_zero(engine):
    """Make sure score won't go below zero"""
    sources = {
        "Transcript": {"coverage_active": True, "visit_limit": 30}, # weight 0.5
        "Portal": {"coverage_active": True, "visit_limit": 20},     # weight 0.7 
        "EDI": {"coverage_active": True, "visit_limit": 10},        # weight 0.9 (Wins, score 0.9)
    }
    # 2 conflicts for visit_limit -> penalty 0.4 -> final score 0.5
    result = engine.reconcile(sources)
    
    assert result.status == RecordStatus.DETERMINED
    assert result.result.visit_limit == 10
    assert result.provenance["visit_limit"] == ["EDI"]
    assert result.per_field_confidence["visit_limit"] == pytest.approx(0.5)

from typing import Dict, List, Any, Tuple
from recon_core.models.models import FieldStatus, RecordStatus, ReconciliationResult, Provenance, TargetFields
from recon_core.constants.constants import BASE_WEIGHTS

class ReconciliationEngine:
    def __init__(self):
        self.target_fields = list(TargetFields.model_fields.keys())

    def reconcile(self, sources: Dict[str, Dict[str, Any]]) -> ReconciliationResult:
        result_fields = {}
        per_field_conf = {}
        provenances_dict = {}
        field_statuses = {}
        
        for field in self.target_fields:
            field_values: Dict[str, Any] = {}
            for source_name, parsed_data in sources.items():
                val = parsed_data.get(field)
                if val is not None:
                    field_values[source_name] = val
                    
            resolved_value, status, provenances = self._resolve_field(field, field_values)
            
            result_fields[field] = resolved_value
            field_statuses[field] = status
            
            if provenances:
                per_field_conf[field] = max(p.confidence_score for p in provenances)
            else:
                per_field_conf[field] = 0.0
                
            provenances_dict[field] = [p.source_name for p in provenances]
            
        all_undetermined = all(status == FieldStatus.NOT_DETERMINED for status in field_statuses.values())
        coverage_status = field_statuses.get("coverage_active", FieldStatus.NOT_DETERMINED)
        coverage_missing_or_unresolved = (
            coverage_status in (FieldStatus.NOT_DETERMINED, FieldStatus.CONFLICT)
        )
        
        if all_undetermined or coverage_missing_or_unresolved:
            record_status = RecordStatus.NOT_DETERMINED
            for field in self.target_fields:
                result_fields[field] = None
                per_field_conf[field] = 0.0
                provenances_dict[field] = []
        else:
            record_status = RecordStatus.DETERMINED
        
        return ReconciliationResult(
            status=record_status,
            result=TargetFields(**result_fields),
            per_field_confidence=per_field_conf,
            provenance=provenances_dict
        )

    def _resolve_field(self, field: str, field_values: Dict[str, Any]) -> Tuple[Any, FieldStatus, List[Provenance]]:
        if not field_values:
            return None, FieldStatus.NOT_DETERMINED, []

        value_groups: Dict[Any, List[str]] = {}
        for source_name, val in field_values.items():
            if val not in value_groups:
                value_groups[val] = []
            value_groups[val].append(source_name)

        best_value = None
        best_score = -1.0
        best_sources = []
        
        for val, sources_for_val in value_groups.items():
            max_weight_in_group = max([BASE_WEIGHTS.get(src, 0.5) for src in sources_for_val])
            if max_weight_in_group > best_score:
                best_score = max_weight_in_group
                best_value = val
                best_sources = sources_for_val

        conflicting_sources = [src for src in field_values.keys() if src not in best_sources]
        has_conflict = len(conflicting_sources) > 0
        
        final_score = best_score
        
        if has_conflict:
            status = FieldStatus.CONFLICT
            final_score = max(0.0, final_score - (0.2 * len(conflicting_sources)))
        else:
            status = FieldStatus.SUCCESS
            if len(best_sources) > 1:
                miss_prob = 1.0
                for src in best_sources:
                    miss_prob *= (1.0 - BASE_WEIGHTS.get(src, 0.5))
                final_score = min(1.0, 1.0 - miss_prob)
                
        provenances = [
            Provenance(
                source_name=src,
                raw_value=best_value,
                confidence_score=final_score,
                parsing_rule_applied=f"reconciled_from_{len(best_sources)}_sources"
            ) for src in best_sources
        ]
        
        return best_value, status, provenances

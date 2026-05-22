import re
from typing import Dict, Any, Optional

def normalize_bool(val: Any) -> Optional[bool]:
    if val is None:
        return None
    s = str(val).strip().lower()
    if s in ('y', 'yes', 'active', 'true', '1', 't'):
        return True
    if s in ('n', 'no', 'inactive', 'false', '0', 'f', 'not required'):
        return False
    return None

def normalize_currency(val: Any) -> Optional[float]:
    if val is None:
        return None
    s = str(val).replace('$', '').replace(',', '').strip()
    try:
        return float(s)
    except ValueError:
        return None

def normalize_int(val: Any) -> Optional[int]:
    if val is None:
        return None
    s = str(val).replace(',', '').strip()
    match = re.search(r'\d+', s)
    if match:
        return int(match.group())
    return None

def _base_payload() -> Dict[str, Any]:
    return {
        "coverage_active": None,
        "copay": None,
        "deductible_remaining": None,
        "visit_limit": None,
        "prior_auth_required": None
    }

def parse_edi(data: str) -> Dict[str, Any]:

    result = _base_payload()
    if not isinstance(data, str):
        return result
        
    segments = data.split('~')
    for segment in segments:
        parts = segment.split('*')
        if not parts:
            continue
            
        key = parts[0].strip().upper()
        if key in ('EB', 'COVERAGE', 'STATUS'):
            for part in parts[1:]:
                if part in ('1', 'Y', 'ACTIVE'):
                    result["coverage_active"] = True
                elif part in ('2', 'N', 'INACTIVE'):
                    result["coverage_active"] = False
        elif key == 'COPAY':
            result["copay"] = normalize_currency(parts[1] if len(parts) > 1 else None)
        elif key == 'DEDUCTIBLE':
            result["deductible_remaining"] = normalize_currency(parts[1] if len(parts) > 1 else None)
        elif key == 'LIMIT':
            result["visit_limit"] = normalize_int(parts[1] if len(parts) > 1 else None)
        elif key == 'AUTH':
            result["prior_auth_required"] = normalize_bool(parts[1] if len(parts) > 1 else None)
            
    return result

def parse_edi_json(data: dict) -> Dict[str, Any]:
    result = _base_payload()
    if not isinstance(data, dict):
        return result
        
    cov = data.get("coverage_active") or data.get("status") or data.get("is_active")
    result["coverage_active"] = normalize_bool(cov)
    
    copay = data.get("copay") or data.get("copay_amount") or data.get("copayAmount")
    result["copay"] = normalize_currency(copay)
    
    ded = data.get("deductible_remaining") or data.get("deductible") or data.get("deductibleRemaining")
    result["deductible_remaining"] = normalize_currency(ded)
    
    limit = data.get("visit_limit") or data.get("max_visits") or data.get("visits")
    result["visit_limit"] = normalize_int(limit)
    
    auth = data.get("prior_auth_required") or data.get("auth_required") or data.get("requires_auth")
    result["prior_auth_required"] = normalize_bool(auth)
    
    return result

def parse_portal(data: str) -> Dict[str, Any]:
    result = _base_payload()
    if not isinstance(data, str):
        return result
    
    status_match = re.search(r'<span>Status:</span>\s*([^<]+)', data, re.IGNORECASE)
    if status_match:
        result["coverage_active"] = normalize_bool(status_match.group(1).strip())
    
    copay_match = re.search(r'<span>Copay:</span>\s*([^<]+)', data, re.IGNORECASE)
    if copay_match:
        result["copay"] = normalize_currency(copay_match.group(1).strip())
    
    ded_match = re.search(r'<span>Deductible left:</span>\s*([^<]+)', data, re.IGNORECASE)
    if ded_match:
        result["deductible_remaining"] = normalize_currency(ded_match.group(1).strip())
        
    limit_match = re.search(r'<span>Visit limit:</span>\s*([^<]+)', data, re.IGNORECASE)
    if limit_match:
        result["visit_limit"] = normalize_int(limit_match.group(1).strip())
    
    auth_match = re.search(r'<span>Auth required:</span>\s*([^<]+)', data, re.IGNORECASE)
    if auth_match:
        result["prior_auth_required"] = normalize_bool(auth_match.group(1).strip())
    
    return result

def parse_transcript(data: str) -> Dict[str, Any]:
    """
    Safely extract fields from raw transcript text using strictly defined regex.
    """
    result = _base_payload()
    if not isinstance(data, str):
        return result

    cov_match = re.search(r'(?:coverage|status|policy)[\'s]*\s+(?:is\s+)?(active|inactive|y|n)', data, re.IGNORECASE)
    if cov_match:
        result["coverage_active"] = normalize_bool(cov_match.group(1))
        
    copay_match = re.search(r'copay\s+(?:(?:should|is)\s+)?(?:be\s+)?(?:\$)?(\d+(?:\.\d{2})?)', data, re.IGNORECASE)
    if copay_match:
        result["copay"] = normalize_currency(copay_match.group(1))
        
    ded_match = re.search(r'deductible\s+(?:remaining\s+)?(?:(?:is|of)\s+)?(?:\$)?(\d+(?:\.\d{2})?)', data, re.IGNORECASE)
    if ded_match:
        result["deductible_remaining"] = normalize_currency(ded_match.group(1))
        
    limit_match = re.search(r'(?:limit(?:\s+of)?|max(?:\s+of)?)\s+(\d+)\s+visits?|(\d+)\s+visit\s+limit', data, re.IGNORECASE)
    if limit_match:
        val = limit_match.group(1) or limit_match.group(2)
        result["visit_limit"] = normalize_int(val)
        
    auth_match = re.search(r'(?:prior\s+)?auth(?:orization)?\s+(?:is\s+)?(?:(?:not\s+)?required|needed|yes|no)', data, re.IGNORECASE)
    if auth_match:
        val_str = auth_match.group(0).lower()
        if 'not' in val_str or 'no' in val_str:
            result["prior_auth_required"] = False
        elif 'require' in val_str or 'need' in val_str or 'yes' in val_str:
            result["prior_auth_required"] = True
            
    return result

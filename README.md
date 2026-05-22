# Benefits Reconciliation Core
**Author:** Eshanka Ruhunuhewa

A deterministic, multi-source benefits reconciliation engine that merges insurance data from EDI, Portal, and Transcript sources into a single trustworthy output with per-field confidence scores and provenance tracking.

## Key Features

- **Deterministic-First:** Strict regex/structural parsing with NO LLM API calls for data extraction.
- **Failure Honesty:** Returns `NOT_DETERMINED` when sources cannot support a confident answer—never fabricates coverage.
- **Weighted Source Hierarchy:** EDI (0.9) > Portal (0.7) > Transcript (0.5).
- **Dynamic Confidence:** Scores reflect agreement and source quality, not hardcoded constants.
- **Real Provenance:** Every field traces to the exact sources that produced it.
- **Strict Pydantic Typing:** Fully utilizes `TargetFields` and `ReconciliationResult` models for strong type safety and IDE autocomplete.

## Output Signature

```python
reconcile(sources) -> {
  result: { <field>: <value | null>, ... },
  per_field_confidence: { <field>: <0.0 .. 1.0>, ... },
  provenance: { <field>: [<source names used>], ... },
  status: "DETERMINED" | "NOT_DETERMINED"
}
```

## Project Structure

```
recon_core/
├── src/
│   ├── main.py                       # End-to-end demonstration script
│   ├── fixtures/                     # Array-based JSON scenarios
│   │   ├── full_agreement.json       # All sources agree (4 scenarios)
│   │   ├── partial_disagreement.json # Some conflicts (4 scenarios)
│   │   ├── all_sources_fail.json     # Failure honesty (4 scenarios)
│   │   └── examples/
│   │       ├── edi.json              # PDF-provided EDI sample
│   │       ├── portal.html           # PDF-provided portal HTML
│   │       └── transcript.txt        # PDF-provided transcript
│   ├── tests/
│   │   └── test_reconciliation.py    # Pytest suite (5 passing scenarios)
│   └── recon_core/
│       ├── models.py                 # Pydantic schemas: TargetFields, ReconciliationResult, Provenance
│       ├── intake/
│       │   └── parsers.py            # Deterministic parsers
│       └── reconciliation/
│           └── engine.py             # Core reconciliation logic with conflict resolution
├── NOTES.md                          # Architecture & design rationale
├── pytest.ini                        # Pytest configuration
├── pyproject.toml                    # Dependencies (pydantic, pytest)
└── README.md                         # Documentation
```

## Installation

```bash
# Install dependencies
uv sync

# Or manually install
pip install pydantic pytest
```

## Running Tests

```bash
# Run the full test suite from the src directory
cd src && uv run pytest tests/test_reconciliation.py -v

# Tests cover:
# - Empty sources (failure honesty)
# - Critical field missing (coverage_active)
# - Full agreement (confidence boost)
# - Conflicts (penalty + highest-weight resolution)
# - Multi-conflict floor (score never goes below 0.0)
```

## Running the Demo

```bash
# Show end-to-end reconciliation with sample data
uv run python src/main.py
```

Output demonstrates:
1. **Full Agreement** – Multiple scenarios where all sources align.
2. **Partial Disagreement** – Includes the PDF sample scenario with conflicts.
3. **All Sources Fail** – Strict `NOT_DETERMINED` guardrails.
4. **PDF Sample Data** – Live parsing of the strictly formatted PDF fixtures.

## The 5 Target Fields

- **coverage_active** (bool): Is the policy active?
- **copay** (float): Patient copayment amount
- **deductible_remaining** (float): Remaining deductible
- **visit_limit** (int): Max visits allowed
- **prior_auth_required** (bool): Does the service need prior authorization?

## Conflict Resolution Policy

When sources disagree on a field:
1. **Select** the value proposed by the highest-weighted source.
2. **Penalize** confidence by `-0.2` per conflicting source.
3. **Record** in provenance exactly which sources supported the winning value.

Example:
- EDI says copay=$20 (weight 0.9), Portal says $30 (weight 0.7)
- Result: copay=$20 (EDI wins), confidence=0.7 (0.9 - 0.2*1), provenance=["EDI"]

## Confidence Scale

- **Single source (best):** 0.9–1.0 (depending on source weight)
- **Multiple sources agreeing:** Probabilistic boost `1.0 - Π(1 - weight_i)`
  - Example: EDI (0.9) + Portal (0.7) = `1.0 - (0.1 × 0.3)` = **0.97**
- **Conflict detected:** Base weight minus `-0.2` per conflict
- **No sources:** **0.0** (NOT_DETERMINED)

## Deterministic Parsing Details

### `parse_edi(data: str)` 
Splits on `~` (segments) and `*` (elements). Maps explicit keys to standard target fields.

### `parse_portal(data: dict)`
Accepts structured JSON objects and handles key aliasing (e.g., `copayAmount` → `copay`). Used for fixture EDI JSON parsing.

### `parse_portal_html(data: str)`
Regex-based extraction from raw HTML markup. Perfectly extracts fields from the PDF portal HTML sample (e.g., `<div class=elig>...<span>Status:</span> Active...</div>`).

### `parse_transcript(data: str)`
Strict regex extraction from free text. Examples:
- `"policy's active"` → `coverage_active = True`
- `"copay should be twenty dollars"` → `copay = 20.0`
- `"prior auth for that service"` → `prior_auth_required = True`

## Failure Honesty Guarantees

1. **Empty input:** Returns `status="NOT_DETERMINED"` with all fields null.
2. **Critical field missing:** If `coverage_active` cannot be resolved, the entire record flips to `NOT_DETERMINED` (all fields reset to null).
3. **Below confidence threshold:** Any field that cannot be confidently determined is explicitly `null` with `confidence=0.0`.

## Technology

- **Language:** Python 3.12
- **Dependencies:** `pydantic`, `pytest`
- **AI Assistance:** GitHub Copilot (Gemini 3.1 Pro Preview)

## Notes & Future Improvements

See [NOTES.md](NOTES.md) for:
- Conflict-resolution rationale
- Confidence scale mathematics
- AI tooling disclosure
- Known gaps and architectural improvements for production use

---

**Time Estimate:** ~2.5 hours of development.

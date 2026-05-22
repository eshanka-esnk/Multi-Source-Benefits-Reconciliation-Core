import json
from recon_core.helpers.parsers import parse_edi, parse_edi_json, parse_portal, parse_transcript
from recon_core.core.engine import ReconciliationEngine

def load_fixtures_scenario(scenario_name: str):
    fixture_path = f"fixtures/{scenario_name}.json"
    with open(fixture_path, 'r') as f:
        return json.load(f)

def demo_example():
    """Demo with the provided sample data from the PDF."""
    print("\n" + "="*70)
    print("DEMO: PDF Example Data")
    print("="*70)

    edi_path = "fixtures/examples/edi.json"
    portal_path =  "fixtures/examples/portal.html"
    transcript_path = "fixtures/examples/transcript.txt"
    
    with open(edi_path) as f:
        edi_data = json.load(f)
    with open(portal_path) as f:
        portal_html = f.read()
    with open(transcript_path) as f:
        transcript = f.read()
    
    edi_parsed = parse_edi(json.dumps(edi_data))
    portal_parsed = parse_portal(portal_html)
    transcript_parsed = parse_transcript(transcript)
    
    print("\nParsed EDI:", edi_parsed)
    print("Parsed Portal:", portal_parsed)
    print("Parsed Transcript:", transcript_parsed)
    
    engine = ReconciliationEngine()
    sources = {
        "EDI": edi_parsed,
        "Portal": portal_parsed,
        "Transcript": transcript_parsed
    }
    result = engine.reconcile(sources)
    
    print("\n--- RECONCILIATION RESULT ---")
    print(f"Status: {result.status.value}")
    print(f"\nFields:")
    for field, value in result.result.model_dump().items():
        confidence = result.per_field_confidence.get(field, 0.0)
        sources_used = result.provenance.get(field, [])
        print(f"  {field}: {value} (confidence: {confidence:.2f}, sources: {sources_used})")

def demo_fixture_scenario(fixture_name: str, description: str):
    """Run a demo with a fixture scenario."""
    print("\n" + "="*70)
    print(f"DEMO: {description}")
    print("="*70)
    
    fixture_data_list = load_fixtures_scenario(fixture_name)
    if isinstance(fixture_data_list, dict):
        fixture_data_list = [fixture_data_list]
        
    for idx, fixture_data in enumerate(fixture_data_list):
        if len(fixture_data_list) > 1:
            print(f"\n" + "-"*30)
            print(f"SCENARIO {idx + 1}")
            print("-"*30)
            
        engine = ReconciliationEngine()
        
        sources = {}
        for source_name, data in fixture_data.items():
            if source_name == "transcript":
                sources[source_name.capitalize()] = parse_transcript(data)
            elif source_name == "portal":
                sources[source_name.capitalize()] = parse_portal(data)
            elif source_name == "edi":
                sources[source_name.capitalize()] = parse_edi_json(data)
        
        print("\nInput Sources:")
        for source_name, parsed in sources.items():
            print(f"  {source_name}: {parsed}")
        
        result = engine.reconcile(sources)
        
        print("\n--- RECONCILIATION RESULT ---")
        print(f"Status: {result.status.value}")
        print(f"\nFields:")
        for field, value in result.result.model_dump().items():
            confidence = result.per_field_confidence.get(field, 0.0)
            sources_used = result.provenance.get(field, [])
            print(f"  {field}: {value} (confidence: {confidence:.2f}, sources: {sources_used})")

def main():
    print("\n" + "#"*70)
    print("# BENEFITS RECONCILIATION CORE - DEMONSTRATION")
    print("#"*70)

    demo_fixture_scenario(
        "full_agreement",
        "Full Agreement - All sources agree"
    )
    
    demo_fixture_scenario(
        "partial_disagreement",
        "Partial Disagreement - Some conflicts (PDF sample scenario)"
    )
    
    demo_fixture_scenario(
        "all_sources_fail",
        "All Sources Fail - Strict failure honesty guardrail"
    )
    
    demo_example()
    
    print("\n" + "#"*70)
    print("# END OF DEMONSTRATION")
    print("#"*70 + "\n")

if __name__ == "__main__":
    main()

"""Structural checks for the v0.3 direction-card source extraction."""
import json
from pathlib import Path

def validate(data):
    errors=[]
    if data.get("schema_version")!="0.3": errors.append("wrong schema version")
    if data.get("status")!="source-extracted; semantic decomposition pending; not production-ready":
        errors.append("inventory must remain explicitly non-production")
    src=data.get("source",{})
    if len(src.get("blob_sha",""))!=40: errors.append("source blob SHA missing")
    cards=data.get("cards",[])
    if len(cards)!=14 or data.get("completeness",{}).get("actual_cards")!=14:
        errors.append("must contain exactly 14 direction cards")
    all_ids=[]
    unit_count=fragment_count=0
    for card in cards:
        units=card.get("source_units",[])
        if not card.get("card_anchor") or not units: errors.append("card anchor/units missing")
        for unit in units:
            unit_count+=1
            all_ids.append(unit.get("id"))
            quote=unit.get("source_quote","")
            if not quote: errors.append("empty source quote")
            for frag in unit.get("fragment_candidates",[]):
                fragment_count+=1
                all_ids.append(frag.get("id"))
                if not frag.get("raw_span") or frag["raw_span"] not in quote:
                    errors.append("fragment is not an exact substring of source quote")
                if frag.get("review_status")!="needs_semantic_review":
                    errors.append("fragment must remain pending semantic review")
            if unit.get("review_status")!="unreviewed_source_extraction":
                errors.append("source unit review state altered")
    if len(all_ids)!=len(set(all_ids)): errors.append("duplicate stable IDs")
    if unit_count!=data.get("extraction",{}).get("source_unit_count"): errors.append("source unit count mismatch")
    if fragment_count!=data.get("extraction",{}).get("fragment_candidate_count"): errors.append("fragment count mismatch")
    if data.get("completeness",{}).get("semantic_atom_completeness") is not False:
        errors.append("semantic completeness must remain false")
    if data.get("completeness",{}).get("element_level_scan_ready") is not False:
        errors.append("element-level scan readiness must remain false")
    return errors

def main():
    p=Path(__file__).with_name("direction_card_inventory_v0.3.json")
    data=json.loads(p.read_text(encoding="utf-8"))
    errors=validate(data)
    if errors: raise SystemExit("\\n".join(errors))
    print("DIRECTION INVENTORY: PASS (source extraction only; semantic review pending)")
if __name__=="__main__": main()

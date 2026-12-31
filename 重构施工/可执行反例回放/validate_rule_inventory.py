"""Fail-closed sanity checks for the source-anchored partial rule inventory."""
from __future__ import annotations
import json
from pathlib import Path

REQUIRED_STOP0={"STOP0-L1-10.16.1","STOP0-L1-10.16.2","STOP0-L1-11.13","STOP0-L0-MORPH"}
def validate_inventory(data:dict)->list[str]:
    errors=[]
    if data.get("status")!="source_anchored_partial_inventory; not a production-complete closed set":
        errors.append("inventory must remain explicitly partial until all source sets are complete")
    sources=data.get("source_assets")
    if not isinstance(sources,list) or {x.get("role") for x in sources if isinstance(x,dict)}!={"L0","L1"}:
        errors.append("pinned L0 and L1 source assets are required")
    else:
        for x in sources:
            if not isinstance(x.get("blob_sha"),str) or len(x["blob_sha"])!=40:
                errors.append(f"{x.get('role')}: invalid source blob SHA")
    cards=data.get("direction_cards",{})
    items=cards.get("items") if isinstance(cards,dict) else None
    if not isinstance(items,list) or len(items)!=14 or len({x.get("anchor") for x in items if isinstance(x,dict)})!=14:
        errors.append("direction card inventory must contain 14 unique source anchors")
    if cards.get("subitem_inventory_status")!="not extracted; no stable component/scenario IDs; second-pass coverage cannot yet be machine-proven":
        errors.append("direction-card subitem gap must remain explicit")
    stop=data.get("stop0",{})
    req=stop.get("requirements",[]) if isinstance(stop,dict) else []
    byid={x.get("id"):x for x in req if isinstance(x,dict)}
    if set(byid)!=REQUIRED_STOP0:
        errors.append("STOP-0 requirement inventory mismatch")
    for key,count in (("STOP0-L1-10.16.1",17),("STOP0-L1-10.16.2",25)):
        x=byid.get(key,{})
        if x.get("declared_count")!=count or x.get("table_item_count")!=count or len(x.get("items",[]))!=count:
            errors.append(f"{key}: declared/table/item count mismatch")
        labels=[i.get("label") for i in x.get("items",[]) if isinstance(i,dict)]
        if len(labels)!=count or len(set(labels))!=count:
            errors.append(f"{key}: missing/duplicate item labels")
    findings=stop.get("audit_findings",[])
    if not any(x.get("id")=="STOP0-DISCREPANCY-PTC" and x.get("severity")=="blocking" for x in findings if isinstance(x,dict)):
        errors.append("PTC/thermal-protector STOP-0 mismatch must remain blocking")
    morph=data.get("morphology_hooks",{})
    mitems=morph.get("items",[]) if isinstance(morph,dict) else []
    if len(mitems)!=10 or len({x.get("id") for x in mitems if isinstance(x,dict)})!=10:
        errors.append("source-anchored morphology register must contain 10 unique entries")
    if morph.get("closed_set_status")!="not established; source has numbered hooks 8-10 plus cross-cutting unnumbered axes and extensions; do not infer missing 1-7 from numbering":
        errors.append("morphology register must not claim closed-set completeness")
    if data.get("stop_rules",{}).get("canonical_closed_set_status")!="not established":
        errors.append("STOP rules must remain non-canonical until cross-reference audit completes")
    return errors

def main():
    path=Path(__file__).with_name("rule_inventory_audit_v0.2.json")
    errors=validate_inventory(json.loads(path.read_text(encoding="utf-8")))
    if errors: raise SystemExit("\n".join(errors))
    print("RULE INVENTORY AUDIT: PASS (partial/source-anchored only; not production complete)")
if __name__=="__main__": main()

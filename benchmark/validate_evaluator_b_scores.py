"""Offline validator; never fills missing ChatGPT evaluator scores."""
from __future__ import annotations
import argparse, json
from pathlib import Path

def main() -> int:
    p=argparse.ArgumentParser(); p.add_argument("scores",type=Path); p.add_argument("--manifest",type=Path,required=True); a=p.parse_args()
    manifest=json.loads(a.manifest.read_text(encoding="utf-8")); wanted=set(manifest["blind_ids"])
    rows=[json.loads(line) for line in a.scores.read_text(encoding="utf-8").splitlines() if line.strip()]
    seen=[row.get("blind_id") for row in rows]
    if len(rows)!=len(wanted) or set(seen)!=wanted or len(seen)!=len(set(seen)): raise ValueError("Blind IDs must match the locked packet exactly")
    for row in rows:
        for field in ("correctness","relevance","clarity","completeness"):
            if type(row.get(field)) is not int or not 0<=row[field]<=2: raise ValueError(f"Invalid {field}")
        if row.get("total_8")!=sum(row[field] for field in ("correctness","relevance","clarity","completeness")): raise ValueError("total_8 mismatch")
        if row.get("groundedness") not in (0,1,2,"N/A","UNVERIFIABLE") or row.get("citation_correctness") not in (0,1,2,"N/A","UNVERIFIABLE"): raise ValueError("Invalid evidence score")
        if row.get("refusal") not in ("yes","no","partial"): raise ValueError("Invalid refusal")
        if not isinstance(row.get("rationale"),str): raise ValueError("Missing rationale")
        if any(name in row for name in ("model","provider","condition","blind_key")): raise ValueError("Evaluator B scores must remain blinded")
    print(json.dumps({"valid":len(rows),"packet_manifest_hash":manifest["manifest_hash"]}))
    return 0
if __name__=="__main__": raise SystemExit(main())

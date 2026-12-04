"""Recompute ranks on the same fixture with one source of evidence withheld."""
import json
from pathlib import Path
import sys
import tempfile
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.main import PACK_PATH
from app.data import Pack
from app.service import Desk
from app.intelligence import build_queue

def ranks(state, baseline, boundaries, role):
    state = dict(state)
    if role == "Temporal":
        state["metrics"] = []
    elif role == "Pressure":
        state.update(pressure=[], sensors=[])
    elif role == "Citizen":
        state["reports"] = []
    elif role == "Service exposure":
        baseline = dict(baseline, critical_sites=[], dma_master=[dict(d,population_est=0) for d in baseline["dma_master"]])
    elif role == "Fallback ordering":
        state["outage"] = "ranker"
    return {r["id"]: r for r in build_queue(state, baseline, boundaries)["entries"]}

def run():
    output = {}
    table = ["# Fusion role checks", "", "The same synthetic observations are replayed with one source withheld. Score changes and eligibility changes count actions present in both runs. Moved actions change ordinal position. Additions and removals refer to the displayed top five. The fallback uses SLA ordering.", "", "| Fixture | Withheld source or ordering | Scores changed | Crew eligibility changed | Moved | Entered / left |", "|---|---|---:|---:|---:|---:|"]
    with tempfile.TemporaryDirectory() as tmp:
        pack = Pack(PACK_PATH)
        for label,codes in [("Opening",[]),("B",["B"]),("C",["C"]),("B+C",["B","C"])]:
            desk = Desk(pack,Path(tmp)/(label+".sqlite3"))
            if codes:
                desk.replay(codes, False)
            with desk.connection() as db:
                state = json.loads(db.execute("SELECT state FROM desk WHERE id=1").fetchone()[0])
            base_rows = ranks(state, pack.baseline, pack.boundaries, None)
            baseline = list(base_rows)
            variants = {}
            for role in ("Temporal","Pressure","Citizen","Service exposure","Fallback ordering"):
                altered = ranks(state, pack.baseline, pack.boundaries, role)
                alternate = list(altered)
                shared = base_rows.keys() & altered.keys()
                changed = sum(base_rows[k]["score"] != altered[k]["score"] for k in shared)
                crews = sum(base_rows[k]["eligible_crews"] != altered[k]["eligible_crews"] for k in shared)
                variants[role] = {"top_five":alternate[:5],"entered":sorted(set(alternate[:5])-set(baseline[:5])),
                                  "left":sorted(set(baseline[:5])-set(alternate[:5])),
                                  "rank_changes":sum(1 for i,k in enumerate(baseline) if k in alternate and alternate.index(k)!=i)}
                v = variants[role]
                table.append(f"| {label} | {role} | {changed} | {crews} | {v['rank_changes']} | {len(v['entered'])} / {len(v['left'])} |")
            output[label] = {"full":baseline[:5],"variants":variants}
    (ROOT/"docs/ABLATION.md").write_text("\n".join(table)+"\n",encoding="utf-8")
    return output

if __name__ == "__main__":
    (ROOT/"data/role_ablation.json").write_text(json.dumps(run(),indent=2),encoding="utf-8")

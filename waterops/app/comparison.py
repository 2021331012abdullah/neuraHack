"""Compare measurements and rank inputs exactly as recorded at two decisions."""
def facts(snapshot, dma):
    area = next((a for a in snapshot["areas"] if a["dma_id"] == dma), {})
    reading = area.get("temporal", {}).get("latest") or {}
    pressure = area.get("pressure", {})
    return {"pressure": pressure.get("status"), "last_live": {
        s["sensor_id"]: s.get("last_live_at") for s in pressure.get("sensors", []) if s.get("sensor_id")},
        "night_flow_kl_h": reading.get("night_flow_kl_h"), "observed_at": reading.get("ts"),
        "quality_effective_at": reading.get("quality_effective_at"), "balance_gap_kl_d": area.get("temporal",{}).get("gap"),
        "report_groups": len(area.get("reports", {}).get("groups", {}))}

def compare(before, after):
    prior = {e["id"]: e for e in before["entries"]}
    current = {e["id"]: e for e in after["entries"]}
    changes = []
    for key in dict.fromkeys([*current,*prior]):
        old, new = prior.get(key, {}), current.get(key, {})
        row = new or old
        def capture(entry, snap):
            if not entry:
                return None
            return {k: entry.get(k) for k in ("rank","score","confidence","next_step","review_required","eligible_crews","contributions","fallback")} | facts(snap,row["dma_id"])
        left, right = capture(old,before), capture(new,after)
        if left != right:
            changes.append({"id":key,"name":row["name"],"title":row["title"],"before":left,"after":right})
    return {"before":before["snapshot_id"], "after":after["snapshot_id"], "changes":changes}

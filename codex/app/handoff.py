"""Render bilingual shift handoffs exclusively from the selected immutable snapshot."""
from .intelligence import decision_references
from .llm import choose_layout

BN_ACTION = {
    "acoustic": "শব্দ শনাক্তকারী যন্ত্র দিয়ে সন্দেহভাজন স্থানটি পরীক্ষা করুন।",
    "verify": "মিটার যাচাই করুন অথবা মাঠ থেকে নতুন রিডিং নিন।",
    "billing": "বিলিং ব্যাচ ও মিটারের রিডিং মিলিয়ে দেখুন।",
    "callback": "অভিযোগকারীর সঙ্গে যোগাযোগ করে স্থান, সময় ও উপসর্গ যাচাই করুন।",
    "telemetry": "সেন্সরের অবস্থা যাচাই করে নতুন রিডিং সংগ্রহ করুন।",
    "demand": "চাহিদা বৃদ্ধি অব্যাহত আছে কি না পর্যবেক্ষণ করুন।",
    "recovery": "পুনরুদ্ধার যাচাই করতে পরবর্তী দৈনিক রিডিং দেখুন।",
    "review": "দায়িত্বপ্রাপ্ত ব্যক্তির সঙ্গে খোলা কাজের তথ্য যাচাই করুন।"}
BN_CONF = {"low": "কম", "medium": "মাঝারি", "high": "বেশি", "unconfirmed": "অনিশ্চিত"}

async def make_handoff(snapshot, key, chooser=choose_layout):
    row = next((r for r in snapshot["entries"] if r["id"] == key), {})
    case = snapshot["cases"].get(key, {})
    if not (row or case):
        raise KeyError(key)
    area = next(a for a in snapshot["areas"] if a["dma_id"] == (row or case)["dma_id"])
    action = (row or case)["action"]
    status = case.get("status", "unassigned")
    blocked = bool(case.get("work_block")) or (action == "acoustic" and row.get("review_required"))
    needs_review = bool(blocked or row.get("review_required") or not row)
    choice = await chooser({"action": action, "case_status": status, "review_required": needs_review,
                            "pressure": area["pressure"]["status"], "reports": area["reports"]["raw"]})
    if status == "closed":
        en, bn = "Case closed. Consult the closure record.", "কেসটি বন্ধ হয়েছে। সমাপ্তির নথি দেখুন।"
    elif status == "escalated":
        en, bn = "Await coordinator review.", "সমন্বয়কারীর পর্যালোচনার অপেক্ষা করুন।"
    elif blocked:
        en, bn = case.get("work_block") or row["next_step"], "মাঠের কাজ স্থগিত। সমন্বয়কারী সেন্সরের তথ্য ও ক্রুর প্রাপ্যতা যাচাই করবেন।"
    elif not row:
        en, bn = "Review the case with its owner before further work.", "পরবর্তী কাজের আগে দায়িত্বপ্রাপ্ত ব্যক্তির সঙ্গে কেসটি যাচাই করুন।"
    else:
        en, bn = row["next_step"], BN_ACTION[action]
        if needs_review:
            en += " Human verification required before acting."
            bn += " পদক্ষেপ নেওয়ার আগে মানব যাচাই প্রয়োজন।"
    if row and row.get("crew_skill") and not row["eligible_crews"] and status == "unassigned":
        en += " No crew is eligible for assignment."
        bn += " বর্তমানে কোনো উপযুক্ত ক্রু নিয়োগ করা যাবে না।"
    owner = case.get("owner")
    refs = list(row.get("evidence_refs") or []) if "evidence_refs" in row else None
    if refs is None:
        order = next((o for o in area["work_orders"] if o["wo_id"] == case.get("wo_id")), None)
        refs = list(decision_references(area, action, order, None, snapshot["as_of"]))
    count = area["reports"]["raw"]
    if count and not any(r["kind"] == "Citizen report group" for r in refs):
        items = {item["report_id"]: item for item in area["reports"]["items"]}
        for group_id, ids in area["reports"]["groups"].items():
            group_items = [items[key_id] for key_id in ids if key_id in items]
            if group_items:
                refs.append({
                    "kind": "Citizen report group",
                    "id": group_id,
                    "usage": "Resolved reports in six-hour window",
                    "at": max(item["ts"] for item in group_items),
                    "fields": {
                        "report_ids": ids,
                        "channels": sorted({item["channel"] for item in group_items}),
                        "location_methods": sorted({item["location_method"] for item in group_items}),
                    },
                })
    lines = []
    def add(en, bn, *kinds):
        lines.append({"en": en, "bn": bn, "refs": [i for i, r in enumerate(refs) if r["kind"] in kinds]})
    current = area["temporal"]["latest"]
    if current:
        stamp = current["ts"]
        nf = current.get("night_flow_kl_h")
        if nf is not None:
            add(f"Night flow {nf} kL/h at {stamp}.", f"{stamp} সময়ে রাতের প্রবাহ {nf} কিলোলিটার/ঘণ্টা।", "Meter observation")
        gap = area["temporal"]["gap"]
        if gap is not None:
            add(f"Water-balance gap {gap} kL/day.", f"পানির হিসাবের ব্যবধান {gap} কিলোলিটার/দিন।", "Meter observation")
    if count:
        add(f"{count} reports in six hours.", f"গত ছয় ঘণ্টায় {count}টি অভিযোগ।", "Citizen report group")
    else:
        add("No citizen reports in six hours.", "গত ছয় ঘণ্টায় কোনো অভিযোগ আসেনি।")
    if choice["layout"]["order"] == "reports_first":
        lines.insert(0, lines.pop())
    pressure = area["pressure"]["status"]
    confidence = area["physical_confidence"]
    pressure_kinds = [k for k in ("Pressure feed status", "Pressure event") if any(r["kind"] == k for r in refs)]
    if not pressure_kinds and any(r["kind"] == "Meter observation" for r in refs):
        pressure_kinds = ["Meter observation"]
    add(f"Pressure feed {pressure}. Physical confidence {confidence}.",
        f"চাপের তথ্যের অবস্থা { {'live':'সচল','offline':'বন্ধ','stale':'পুরোনো'}.get(pressure,'অজানা') }। ভৌত প্রমাণের আস্থা {BN_CONF.get(confidence,'অনিশ্চিত')}।",
        *pressure_kinds)
    unavailable = snapshot.get("unavailable_roles") or []
    if unavailable or row.get("fallback"):
        labels = ", ".join(unavailable) if unavailable else "ranker"
        add(f"System fallback active ({labels} unavailable). Generic safeguard: verify evidence manually before acting.",
            "সিস্টেম বিকল্প মোডে চলছে। সাধারণ সতর্কতা: পদক্ষেপ নেওয়ার আগে নিজে প্রমাণ যাচাই করুন।")
    return {"case_id": key, "owner": owner, "status": status, "dma": area["name"],
            "snapshot_id": snapshot["snapshot_id"], "as_of": snapshot["as_of"], "generation": choice,
            "heading_en": "Shift handoff" if choice["layout"]["style"] == "shift" else "Case brief",
            "heading_bn": "পালা হস্তান্তর" if choice["layout"]["style"] == "shift" else "কেসের সারাংশ",
            "review_required": needs_review, "next_en": en, "next_bn": bn, "lines": lines, "references": refs}

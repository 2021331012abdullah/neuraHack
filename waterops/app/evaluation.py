"""Blind, independent human review on fresh synthetic incident narratives."""
import json
from .intelligence import group_reports

# Pairs are newly authored for this fixed review exercise, never used for threshold tuning.
EXAMPLES = [
    ("DMA-MDP-007","মিরপুর দশের নীল ফটকে সাড়ে আটটায় কল শুকনো ছিল।","Forwarding the blue-gate message: dry tap at half past eight, Mirpur ten."),
    ("DMA-DHN-003","আমি সাতাশের ক্লিনিকে নিজের কল থেকে এক বালতি ভরতে কুড়ি মিনিট গুনেছি।","Ami 27 er bakery te kaj kori, nijer sink e jol aste onek deri; clinic er kotha jani na."),
    ("DMA-GUL-014","বেড়িবাঁধের পুরোনো রাস্তায় বৃষ্টির পানি জমেছে, কল ঠিক আছে।","Beribadh purono road e bashar tap e jol nai, rastay brishtir pani dekhi nai."),
    ("DMA-MDP-007","মিরপুর দশ, টিকিট ঘরের পানির কল থেকে কাদা আসছে।","Quoting my ticket booth complaint from Mirpur 10: muddy tap water."),
    ("DMA-DHN-003","শংকরে সাদা গেটের পাইপে শোঁ শোঁ শব্দ শুনলাম।","Shankar sada gate e shobdo shunsi, kothay theke bolte parbo na."),
    ("DMA-GUL-014","আমি বেড়িবাঁধের চায়ের দোকানের কল দেখেছি, চাপ অল্প।","I checked the school kitchen myself at Beribadh; the water is barely flowing there too."),
    ("DMA-MDP-007","কাজীপাড়ার বাসায় পানি ঠিক আছে কিন্তু বিল দ্বিগুণ।","Kazipara: amar ghore bill thik ache, kintu pipe theke pani ber hoy na."),
    ("DMA-DHN-003","সাতাশ নম্বর সড়ক, লাল শাটারের পাশের মিটারের ঢাকনা দুলছে।","Reposting the red shutter meter-cover message from Road 27; same location and observation."),
    ("DMA-GUL-014","বসিলায় ফুটপাথ ভেজা। পাইপ কি না জানি না।","Bosila footpath veja, karon keu janen?"),
    ("DMA-MDP-007","দশ নম্বর বাজারের পূর্ব পাশ, কল থেকে লালচে পানি।","East side of market ten: sending the same reddish-water complaint again as requested."),
    ("DMA-DHN-003","সকালে স্কুলের দারোয়ান হিসেবে ট্যাংক খালি পেলাম।","Ami pasher pharmacy te achhi. Amader alada tank o dupure khali dekhlam."),
    ("DMA-GUL-014","বাঁধের মোড়ে মিটার ঘুরছে অথচ দোকান বন্ধ।","Badh er morer dokan bondho, shamner hydrant e pani chuiye porchhe."),
]
LABELS = {"repost","independent","different","uncertain"}

def questions():
    return [{"id":f"P{i:02}", "dma":dma, "left":a, "right":b} for i,(dma,a,b) in enumerate(EXAMPLES,1)]

def grade(desk, reviewer, labels):
    rows = questions()
    if set(labels) != {p["id"] for p in rows} or not set(labels.values()) <= LABELS:
        raise ValueError("Label every pair before scoring.")
    by_dma = {}
    for p in rows:
        for side in ("left","right"):
            by_dma.setdefault(p["dma"],[]).append({"text":p[side], "report_id":p["id"]+side,
                  "ts":"2025-12-01T17:00:00Z","channel":"synthetic","issue":"review"})
    result = {}
    for name in ("ONNX v4", "TF-IDF"):
        suggested = set()
        for group in by_dma.values():
            matched = group_reports(group, force_lexical=name=="TF-IDF")
            if matched["matcher"] != name:
                raise RuntimeError("Both matchers must be available for evaluation.")
            suggested.update(tuple(p["reports"]) for p in matched["possible_duplicates"])
        flagged = {q["id"] for q in rows if (q["id"]+"left",q["id"]+"right") in suggested}
        known = {k for k,v in labels.items() if v=="repost"}
        judged = {k for k,v in labels.items() if v!="uncertain"}
        tp = len(flagged & known)
        result[name] = {"known_reposts":len(known),"recovered":tp,"suggestions":len(flagged),
                        "independent_or_different_flagged":len((flagged & judged)-known),
                        "uncertain_flagged":len(flagged-judged),
                        "precision":tp/len(flagged & judged) if flagged & judged else None,
                        "recall":tp/len(known) if known else None}
    with desk.connection() as con:
        con.execute("CREATE TABLE IF NOT EXISTS blind_reviews (reviewer TEXT PRIMARY KEY, labels TEXT, results TEXT)")
        con.execute("INSERT OR REPLACE INTO blind_reviews VALUES(?,?,?)",(reviewer,json.dumps(labels),json.dumps(result)))
    return {"reviewer":reviewer,"results":result}

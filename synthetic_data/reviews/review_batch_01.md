# Manual Quality Review Log — Batch 1 (`citizen_reports_batch_01.json`)

- **Reviewed file:** `c:\Users\Abdullah Al Mahmud\Desktop\hack\synthetic_data\raw\citizen_reports_batch_01.json`
- **Reference spec & authoritative data:** `prompt.txt`, `Data_Pack/samples/dma_master.csv`, `landmark_gazetteer.csv`, `critical_sites.csv`
- **Coverage read manually:** All 3,974 lines (`1..650`, `651..1300`, `1301..1950`, `1951..2600`, `2601..3250`, `3251..3974`) — **30 clusters, 240 messages, 24 `explicit_hard_negative_pairs`, 20 `gazetteer_alias_expansions`**.
- **Edits applied manually via `edit_file`:** 56 messages (across 25 clusters), 3 hard negative pairs (`HN-008`, `HN-009`, `HN-024`), and 2 gazetteer entries.

---

## Audit Summary by Checklist Area

1. **Authoritative DMA Grounding:**
   - Verified zero Gulshan leakage in `DMA-GUL-014` (all clusters properly grounded in Mohammadpur Beribadh, Bosila, Tajmahal Rd, Town Hall, Adabor, Noorjahan Rd, Mohammadpur Community Clinic, Beribadh Govt Primary School).
   - Verified zero Mohammadpur leakage in `DMA-MDP-007` (Mirpur-10, Golchottor, Kazipara, Shewrapara, Senpara Parbata, Mirpur-10 High School) and `DMA-MDP-019` (Mirpur-12, Pallabi, Kalshi Rd, Mirpur 11 Block B).
   - Fixed `SYN-RPT-0029` (`B1_DHN003_BILL_01`) where `is_location_ambiguous: false` previously had only `"diagnostic center side"` with no resolvable neighborhood/street anchor; added `"satmasjid rd"`.
2. **Naturalness, Bangla/Banglish Grammar & Anti-Repetition:**
   - Removed the repetitive `"পাইপ ফাটে"` / `"লাইন ফাটে"` grammatical artifact across 7 colloquial Bangla messages (`SYN-RPT-0003`, `0017`, `0098`, `0115`, `0123`, `0171`, `0178`), replacing with varied natural Dhaka forms (`ফাইটা`, `ফেটে`, `ফাটসে`, `লিক হইয়া`).
   - Fixed unnatural/literal Bangla phrasing in `SYN-RPT-0010`, `0084`, `0106`, `0129`, `0138`, `0145`, `0169` (`পিচ গলে` -> `পিচের ফাটল ভেদ করে`), `0177`, `0186` (`দুর্গন্ধযুক্ত বালি` -> `বালুমিশ্রিত ও দুর্গন্ধযুক্ত লালচে ঘোলা পানি`), `0235`, `HN-009`.
   - Removed prompt-jargon leakage (`service manifold`, `acoustic team`, `acoustic check`, `acoustic whistling`, `survey team`, `water dryout`, `brown turbid water`, `complete no water outage`) in `SYN-RPT-0040`, `0054`, `0159`, `0166`, `0174`, `0176`, `0181`, `0182`, `0184`, `0190`, `0206`, `0222`, and `HN-008`.
   - Broke repetitive `"Forwarded: ..."` openings (reduced from 24/30 viral reposts down to 5) and added Bangla/Mixed viral repost diversity (`SYN-RPT-0031`, `0056`, `0128`, `0192`, `0232`).
   - Varied repetitive `"Caller..."` call-center intake openings (`SYN-RPT-0008`, `0032`, `0087`, `0191`, `0216`, `0231`).
3. **Metadata Consistency:**
   - Fixed 3 SMS fragments tagged `true_lang: "banglish"` that previously had no Banglish tokens besides place names (`SYN-RPT-0013`, `0149`, `0165`) so they genuinely contain Banglish shorthand.
   - Verified 3/3/2 `dma_id_hint` / landmark-only / `is_location_ambiguous` split, `explicit_duplicate_of` (1–2 per cluster, intra-cluster), timestamps (UTC within burst window), and `issue_type` alignment across all 30 clusters.
4. **Guardrails:**
   - Confirmed zero PII, zero `ground_truth_tag`, and zero theft/illegal accusations; also softened `"line kete dise naki"` in `SYN-RPT-0212` to `"line bondho kore dise naki"` to eliminate any ambiguity around line-cutting phrasing.

---

## Detailed Change Log

| ID / Entry | Cluster / Section | Reason | Before -> After Summary |
|---|---|---|---|
| `SYN-RPT-0003` | `B1_GUL014_BURST_01` | Ungrammatical `পাইপ ফাটে` | `পাইপ ফাটে` -> `পাইপ ফাইটা` |
| `SYN-RPT-0007` | `B1_GUL014_BURST_01` | Repetitive `Forwarded:` prefix | `Forwarded: clinic er samne...` -> `Same obostha clinic er samne!!...` |
| `SYN-RPT-0008` | `B1_GUL014_BURST_01` | Repetitive `Caller reports...` opening | `Caller reports pressurized water...` -> `Control room ticket: pressurized water...` |
| `SYN-RPT-0010` | `B1_GUL014_BILL_01` | Temporal clarity on Nov 1 | `চলতি মাসের পানির বিল` -> `এবারের পানির বিল` |
| `SYN-RPT-0013` | `B1_GUL014_BILL_01` | `true_lang: banglish` lacked Banglish words | `beri bandh bill spike 3x meter mismatch pls recheck` -> `beri bandh bill 3x beshi ashche meter check pls` |
| `SYN-RPT-0017` | `B1_DHN003_BURST_01` | Ungrammatical `লাইন ফাটে` | `ধানমন্ডি ২৭ এর... লাইন ফাটে` -> `ধানমন্ডি ২৭-এর... লাইন ফেটে` |
| `SYN-RPT-0029` | `B1_DHN003_BILL_01` | Missing resolvable landmark with `is_location_ambiguous: false` | `diagnostic center side wrong water bill...` -> `satmasjid rd diagnostic center wrong bill recheck needed` |
| `SYN-RPT-0031` | `B1_DHN003_BILL_01` | Repetitive `Forwarded:` + add Bangla viral repost | Banglish `Forwarded: ei block er bill...` -> `bn` (`noisy_lang_tag: bn`) `একই অবস্থা আমাদের বিল্ডিংয়েও...` |
| `SYN-RPT-0032` | `B1_DHN003_BILL_01` | Repetitive `Caller complains...` opening | `Caller complains of sudden billing...` -> `Billing desk escalation: subscriber reports sudden cycle discrepancy...` |
| `SYN-RPT-0040` | `B1_MOT012_LEAK_01` | Repetitive `Forwarded:` + prompt jargon `acoustic team` | `Forwarded: ei lane e... acoustic team pathan` -> `Same issue amader lane eo... keu leak check korar lok pathan` |
| `SYN-RPT-0054` | `B1_BRD005_VALVE_01` | Prompt jargon `service manifold` | `service manifold valve টা` -> `রাস্তার main valve টা` |
| `SYN-RPT-0056` | `B1_BRD005_VALVE_01` | Repetitive `Forwarded:` + mixed viral diversity | Banglish `Forwarded: ei morer valve chamber...` -> `mixed` (`bn`) `ভাই এই মোড়ের valve বক্স থেকে...` |
| `SYN-RPT-0080` | `B1_GUL014_QUAL_01` | Repetitive `Forwarded:` prefix | `Forwarded: ei elakay...` -> `Alert!! Amader diker tap eo...` |
| `SYN-RPT-0084` | `B1_DHN003_LOWP_01` | Awkward Bangla phrasing | `সাতমসজিদ রোড জিগাতলা পাশে` -> `সাতমসজিদ রোডের জিগাতলা মোড়ের দিকে` |
| `SYN-RPT-0087` | `B1_DHN003_LOWP_01` | Repetitive `Caller complains...` opening | `Caller complains of minimal...` -> `Intake log: resident complains of minimal...` |
| `SYN-RPT-0088` | `B1_DHN003_LOWP_01` | Repetitive `Forwarded:` prefix | `Forwarded: ekhaneo sokal...` -> `Same problem here too!! Sokal theke...` |
| `SYN-RPT-0096` | `B1_DHN003_MAINT_01` | Repetitive `Forwarded:` prefix | `Forwarded: ajker maintenance shut down...` -> `Area notice share kortesi: ajker maintenance kajer jonno...` |
| `SYN-RPT-0098` | `B1_JTR002_BURST_01` | Ungrammatical `পাইপ ফাটে` | `পাইপ ফাটে পানির ফোয়ারা উঠতেসে` -> `পাইপ ফাটসে আর পানির ফোয়ারা উঠতেসে` |
| `SYN-RPT-0106` | `B1_JTR002_BILL_01` | Stiff phrasing & temporal clarity | `চলতি মাসের পানির বিলে অতিরিক্ত অঙ্ক যোগ হয়েছে` -> `এবারের পানির বিলে অস্বাভাবিক বেশি টাকা এসেছে` |
| `SYN-RPT-0112` | `B1_JTR002_BILL_01` | Repetitive `Forwarded:` prefix | `Forwarded: ei elakay ei mashe...` -> `Amader goliteo sobar ei mashe...` |
| `SYN-RPT-0115` | `B1_MOT012_BURST_01` | Ungrammatical `পাইপ ফাটে` & formal `অফিসগামী` mismatch | `আরামবাগ মোড়ের ফকিরাপুল রাস্তায় পাইপ ফাটে... অফিসগামী মানুষ` -> `আরামবাগ মোড় থেকে ফকিরাপুল যাবার রাস্তায় পাইপ ফাইটা... অফিসের লোকজন` |
| `SYN-RPT-0120` | `B1_MOT012_BURST_01` | Repetitive `Forwarded:` prefix | `Forwarded: ei morer rastay...` -> `Urgent share!! Morer rastay... 🚨` |
| `SYN-RPT-0123` | `B1_BRD005_BURST_01` | Ungrammatical `পাইপ ফাটে` | `পাইপ ফাটে দোকানের সামনে ঢুকতে পারতেসি না` -> `পাইপ ফাটসে, দোকানেই ঢুকতে পারতেসি না` |
| `SYN-RPT-0128` | `B1_BRD005_BURST_01` | Repetitive `Forwarded:` + add Bangla viral repost | Banglish `Forwarded: ei market rasta...` -> `bn` (`bn`) `সকাল থেকে বাজারের গলিতে পাইপ ফেটে...` |
| `SYN-RPT-0129` | `B1_MDP007_OUTAGE_01` | Unnatural Bangla `ব্লক এ` | `মিরপুর-১০ ব্লক এ ও` -> `মিরপুর-১০ এর 'এ' ব্লক ও` |
| `SYN-RPT-0138` | `B1_MDP019_OUTAGE_01` | Unnatural `পানির লাইন একদম শুষ্ক` | `পানির লাইন একদম শুষ্ক রয়েছে` -> `কল পুরোপুরি শুকিয়ে গেছে` |
| `SYN-RPT-0145` | `B1_UTT011_BILL_01` | Stiff phrasing `দ্বিগুণ অঙ্ক` | `বিলে হঠাৎ দ্বিগুণ অঙ্ক এসেছে` -> `বিল হঠাৎ দ্বিগুণ এসেছে` |
| `SYN-RPT-0149` | `B1_UTT011_BILL_01` | `true_lang: banglish` lacked Banglish words | `rajlakshmi side water bill double mismatch check pls` -> `rajlakshmi side e bill double ashche meter check pls` |
| `SYN-RPT-0152` | `B1_UTT011_BILL_01` | Repetitive `Forwarded:` prefix | `Forwarded: ei mashe shobar bill...` -> `Same issue in our building too—water bill double ashche...` |
| `SYN-RPT-0159` | `B1_UTT011_VALVE_01` | Jargon `street junction valve` | `পাশের street junction valve টা দিয়ে` -> `পাশের গলির street valve জয়েন্টটা দিয়ে` |
| `SYN-RPT-0160` | `B1_UTT011_VALVE_01` | Repetitive `Forwarded:` prefix | `Forwarded: ei lane er valve box...` -> `Plz share koren, lane er valve box...` |
| `SYN-RPT-0165` | `B1_MDP007_VALVE_01` | `true_lang: banglish` lacked Banglish words | `mirpr 10 kazipara valve joint leak since 8am` -> `mirpr 10 kazipara valve joint theke pani leak 8am` |
| `SYN-RPT-0166` | `B1_MDP007_VALVE_01` | Jargon `junction valve seal` | `junction valve seal থেকে` -> `রাস্তার valve জয়েন্ট থেকে` |
| `SYN-RPT-0168` | `B1_MDP007_VALVE_01` | Repetitive `Forwarded:` prefix | `Forwarded: ei morer valve chamber...` -> `Same thing happening at our morer valve box...` |
| `SYN-RPT-0169` | `B1_MDP019_LEAK_01` | Meaning error `পিচ গলে` ("tar melting") | `১১ ব্লক বি... পিচ গলে পরিষ্কার পানি চুইয়ে উঠছে` -> `১১ 'বি' ব্লক... পিচের ফাটল ভেদ করে পরিষ্কার পানি চুইয়ে উঠছে` |
| `SYN-RPT-0171` | `B1_MDP019_LEAK_01` | `পাইপ ফাটে` + 6:46 AM time mismatch (`সারাদিন`) | `১১ ব্লক বি মোড়ের... রোদের মধ্যেও সারাদিন... পাইপ ফাটে` -> `১১ নম্বরের বি ব্লক মোড়ের... শুকনা মৌসুমেও সবসময়... পাইপ লিক হইয়া` |
| `SYN-RPT-0174` | `B1_MDP019_LEAK_01` | Prompt jargon `unexposed subsurface` / `acoustic whistling` | `An unexposed subsurface leak... faint acoustic whistling.` -> `Clean water has been oozing continuously... underground hissing sound.` |
| `SYN-RPT-0176` | `B1_MDP019_LEAK_01` | Repetitive `Forwarded:` + jargon `acoustic check` | `Forwarded: matir niche... acoustic check dorkar` -> `Amader rasta teo matir niche... leak check dorkar` |
| `SYN-RPT-0177` | `B1_GUL014_LEAK_01` | Overly literary phrasing | `স্বচ্ছ পানি চুইয়ে ড্রেনে গড়াচ্ছে` -> `পরিষ্কার পানি চুইয়ে ড্রেনে যাচ্ছে` |
| `SYN-RPT-0178` | `B1_GUL014_LEAK_01` | Ungrammatical `পাইপ ফাটে` + similarity to `0171` | `রোদের দিনেও ভিজা থাকে, নিচে পাইপ ফাটে...` -> `কোনো বৃষ্টি ছাড়াই পাকা রাস্তা ভিজা হয়ে আছে, মনে হয় নিচে পাইপ ফেটে...` |
| `SYN-RPT-0181` | `B1_GUL014_LEAK_01` | Prompt jargon `Acoustic whistling` | `Acoustic whistling and steady...` -> `A steady underground hissing sound and clean water...` |
| `SYN-RPT-0182` | `B1_GUL014_LEAK_01` | Unnatural mixed English `whistling sound` | `dry weather এও সবসময় wet patch আর whistling sound` -> `কোনো বৃষ্টি ছাড়াই সবসময় wet patch আর নিচ থেকে শোঁ শোঁ শব্দ হচ্ছে` |
| `SYN-RPT-0184` | `B1_GUL014_LEAK_01` | Repetitive `Forwarded:` + jargon `survey team` | `Forwarded: bhor theke... survey team pathan` -> `Ekdom shukna dineo bhor theke... WASA lok pathiye check koran` |
| `SYN-RPT-0186` | `B1_DHN003_QUAL_01` | Illogical `দুর্গন্ধযুক্ত বালি` | `লালচে ঘোলা পানি ও দুর্গন্ধযুক্ত বালি` -> `বালুমিশ্রিত ও দুর্গন্ধযুক্ত লালচে ঘোলা পানি` |
| `SYN-RPT-0190` | `B1_DHN003_QUAL_01` | Unnatural mixed `brown turbid water` | `brown turbid water... line contamination` -> `ঘোলাটে brown water... line এ ময়লা ঢুকসে নাকি` |
| `SYN-RPT-0191` | `B1_DHN003_QUAL_01` | Repetitive `Caller complains...` opening | `Caller complains of dark sediment...` -> `Hotline intake: subscriber reports dark sediment...` |
| `SYN-RPT-0192` | `B1_DHN003_QUAL_01` | Repetitive `Forwarded:` + add Bangla viral repost | Banglish `Forwarded: ei elakar tankite...` -> `bn` (`bn`) `সতর্কবার্তা: আজকে আমাদের দিকের ট্যাংকিতে...` |
| `SYN-RPT-0206` | `B1_MDP007_RUMOR_01` | Prompt jargon `water dryout` | `whole area তে water dryout হবে!!` -> `whole area তে water supply off থাকবে!!` |
| `SYN-RPT-0212` | `B1_UTT011_RUMOR_01` | Soften `line kete dise` wording | `line kete dise naki` -> `line bondho kore dise naki` |
| `SYN-RPT-0215` | `B1_UTT011_RUMOR_01` | Repetitive `Forwarded:` prefix | `Forwarded: ajke dupurer por...` -> `Shobai alert hon!! Shuna gelo dupurer por...` |
| `SYN-RPT-0216` | `B1_UTT011_RUMOR_01` | Repetitive `Caller asking...` opening | `Caller asking to verify viral social rumor...` -> `Verification call: resident asking about viral social rumor...` |
| `SYN-RPT-0222` | `B1_UTT011_HEAT_01` | Stiff code-mixing | `প্রচণ্ড 37C heatwave এর afternoon peak hours এ` -> `দুপুরের ৩৭ ডিগ্রি গরমে afternoon peak time এ` |
| `SYN-RPT-0224` | `B1_UTT011_HEAT_01` | Repetitive `Forwarded:` prefix | `Forwarded: ei bikaler gorom e...` -> `Same obostha ekhaneo, bikaler gorom e...` |
| `SYN-RPT-0231` | `B1_JTR002_HEAT_01` | Repetitive `Caller reports...` opening | `Caller reports predictable 3pm-6pm...` -> `Afternoon hotline note: resident reports predictable 3pm-6pm...` |
| `SYN-RPT-0232` | `B1_JTR002_HEAT_01` | Repetitive `Forwarded:` + add Bangla viral repost | Banglish `Forwarded: ei gorom e bikale...` -> `bn` (`bn`) `আমাদের দিকেও সেম ভাই, এই গরমে বিকালে...` |
| `SYN-RPT-0235` | `B1_BRD005_HEAT_01` | Literary `সন্ধ্যা পেরোলে` in colloquial FB post | `সন্ধ্যা পেরোলে বাড়ে!` -> `রাত হইলে আবার বাড়ে!` |
| `HN-008` | Hard Negatives | Unnatural `complete no water outage` label phrasing | `complete no water outage` -> `একদম water supply off` (both `text_a` and `text_b`) |
| `HN-009` | Hard Negatives | Unnatural Bangla `ব্লক এ` / `লাইন শুকনো` | `ব্লক এ... লাইন শুকনো` -> `এর 'এ' ব্লক... কল পুরো শুকনা` / `পুরো ব্লকেই সরবরাহ বন্ধ` |
| `HN-024` | Hard Negatives | Artificial `"Forwarded rumor:"` prefix | `Forwarded rumor: Uttara Sector 7...` -> `Uttara Sector 7... বলে গ্রুপে গুজব ছড়াইসে, অথচ...` |
| `DMA-DHN-003` | Gazetteer | Abbreviated road alias coverage | Added `"satmasjid rd"` to `Satmasjid Road & Jigatola` |
| `DMA-MDP-019` | Gazetteer | Local Bangla block alias coverage | Added `"বি ব্লক পল্লবী"` to `Kalshi Road & Mirpur 11 Block B` |

---

## Validation Output

Command:
```
python "c:\Users\Abdullah Al Mahmud\Desktop\hack\synthetic_data\validate_citizen_batch.py" "c:\Users\Abdullah Al Mahmud\Desktop\hack\synthetic_data\raw\citizen_reports_batch_01.json"
```
Result:
```
VALIDATION PASSED: batch=dhaka_nrw_synth_batch_01 clusters=30 messages=240 hard_neg=24 gazetteer=20
```

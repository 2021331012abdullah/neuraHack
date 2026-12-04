# Manual Quality Review & Edit Log — Batch 2 (`dhaka_nrw_synth_batch_02`)

- **Reviewed file:** `synthetic_data/raw/citizen_reports_batch_02.json`
- **Specification & authoritative references:** `prompt.txt` (lines 1–169), Data_Pack `dma_master.csv`, `landmark_gazetteer.csv`, `critical_sites.csv`
- **Review scope:** Manually read all 3,964 lines (`1..650`, `651..1300`, `1301..1950`, `1951..2600`, `2601..3250`, `3251..3964`), covering:
  - **30** `incident_clusters`
  - **240** citizen messages (`SYN-RPT-0241` – `SYN-RPT-0480`)
  - **24** `explicit_hard_negative_pairs` (`HN-025` – `HN-048`)
  - **20** `gazetteer_alias_expansions`

## Audit Summary Across Checklist Dimensions

1. **Authoritative DMA Grounding:**
   - Verified zero Gulshan leakage in `DMA-GUL-014` (all clusters properly grounded in Mohammadpur Beribadh, Bosila, Adabor, Tajmahal Rd, Noorjahan Rd, Town Hall, Mohammadpur Community Clinic, Beribadh Govt Primary School).
   - Verified zero Mohammadpur leakage in `DMA-MDP-007` (Mirpur-10 Block A, Golchottor, Kazipara, Shewrapara, Senpara Parbata, Mirpur-10 High School) and clean separation from `DMA-MDP-019` (Mirpur-12 Pallabi, Kalshi Road, Mirpur 11 Block B).
   - Fixed two landmark-only messages (`SYN-RPT-0274`, `SYN-RPT-0306`) that previously mentioned only a generic clinic/hospital without a gazetteer-resolvable area alias while marked `is_location_ambiguous: false`, plus strengthened Golchottor aliases on `SYN-RPT-0242`, `SYN-RPT-0246`, and `SYN-RPT-0250`, and removed explicit `"Dhanmondi"` tokens from `dma_id_hint: null` messages `SYN-RPT-0302` and `SYN-RPT-0441` (replaced with `"Lake Circus"`).
2. **Naturalness, Local Idiom & Anti-Repetition:**
   - Replaced 25 of 29 repetitive `"Forwarded: "` / `"Fwd: "` viral-repost openings across clusters with varied Dhaka WhatsApp/Facebook repost styles (`"Same obostha..."`, `"Share kora notice: ..."`, `"Office group share: ..."`, `"Alert!! ..."`, etc.), retaining `"Forwarded: "` on only 4 clusters (`0247`, `0279`, `0319`, `0479`).
   - Diversified repeated `call_center` (`"Caller reports/notes/asking..."`) and `web_portal` (`"A pressurized distribution main..."` / `"A service manifold valve..."`) sentence openings.
   - Corrected Banglish/Bangla typos and awkward collocations (`"hantu"` → `"hatu"`, `"ek bondhuo"` → `"ek binduo"`, `"haspatal ghat"` → `"hospital gate"`, `"kalche gada"` → `"kalche ghola"`, `"chhotachhuti kortese"` → `"chhitke porche"`, `"চাপ পাতলা হইছে"` → `"পানির চাপ কইমা গেছে"`, `"রাস্থায়"` → `"রাস্তায়"`, `"পাইপ ফাটে"` → `"পাইপ ফাইটা"`, `"ভেসে থাকসে"` → `"ভিজা থাকসে"`, `"Parbata র"` → `"Parbata-র"`).
   - Fixed UTC+6 Dhaka local-time mismatches where complaint timestamps preceded the stated clock hour or implied an already-expired window (`SYN-RPT-0252`, `0256`, `0271`, `0272`, `0273`, `0322`, `0327`, `0337`, `0345`, `0349`, `0373`, `0417`).
3. **Metadata Consistency:**
   - Verified `true_lang` (`bn`/`en`/`banglish`/`mixed`) and `noisy_lang_tag` (`bn`/`en`) alignment across all 240 messages.
   - Verified 3/3/2 (`dma_id_hint` present / landmark-only `null` / ambiguous `null`) split, `issue_type` alignment, `critical_site_type` alignment (fixed `Clinic` → `Hospital` on `SYN-RPT-0415`), and `explicit_duplicate_of` integrity (1–2 per cluster, strictly later timestamps).
4. **Guardrails:**
   - Confirmed zero PII (phone numbers, names, flat/house numbers, emails, NIDs), zero theft/illegal claims, and zero `ground_truth_tag` fields.
5. **Hard Negatives & Gazetteer:**
   - Verified all 24 pairs (`HN-025`–`HN-048`) and 20 gazetteer entries; fixed typo in `HN-027`, anchored `HN-048` (`Mirpur-10`), and added corresponding Banglish/Bangla aliases (`"১০ নম্বর গোলচত্বর"`, `"১১ নম্বর ব্লক বি"`, `"lake circus"`, `"লেক সার্কাস"`).

## Exact Changes Applied via `edit_file`

67 citizen messages across 29 clusters (all except `B2_JTR002_QUAL_10`), 2 hard negative pairs, and 3 gazetteer entries were manually edited:

| ID / Entry | Cluster / Section | Reason | Before → After Summary |
| :--- | :--- | :--- | :--- |
| `SYN-RPT-0242` | `B2_MDP007_BURST_01` | Bangla typo, colloquial verb, landmark specificity | `গোলচত্বরের স্কুলের সামনের রাস্থায় বড় পাইপ ফাটে` → `১০ নম্বর গোলচত্বরের স্কুলের সামনের রাস্তায় বড় পাইপ ফাইটা` |
| `SYN-RPT-0244` | `B2_MDP007_BURST_01` | Banglish typo & grammar | `golchottor dike ... hantu soman` → `golchottorer dike ... hatu soman` |
| `SYN-RPT-0246` | `B2_MDP007_BURST_01` | Landmark specificity & natural phrasing | `Golchottor এর ... পুরো evening road flood হয়ে গেছে` → `১০ নং Golchottor এর ... সন্ধ্যায় পুরো রাস্তা flood হয়ে গেছে` |
| `SYN-RPT-0250` | `B2_MDP007_MAINT_02` | Landmark specificity, echo removal, ASCII digit variety | `গোলচত্বরের স্কুলের গলিতে নাকি সকাল ৯টা` → `১০ নম্বর গোলচত্বরের গলিতে নাকি সকাল 9টা` |
| `SYN-RPT-0252` | `B2_MDP007_MAINT_02` | Time mismatch (03:52Z = 9:52 AM Dhaka) & Banglish syntax | `ekhon duita baje tokhon porjonto ki bondho thakbe?` → `dupur 2ta porjonto ki bondho thakbe?` |
| `SYN-RPT-0254` | `B2_MDP007_MAINT_02` | Mixed-script spacing | `Senpara Parbata র` → `Senpara Parbata-র` |
| `SYN-RPT-0256` | `B2_MDP007_MAINT_02` | Time mismatch (05:05Z = 11:05 AM) & vary `Fwd:` | `Fwd: ... 2ta porjonto cholar kotha` → `Same update: Notice onujayi 11tar moddhe ajker valve servicing shesh howar kotha...` |
| `SYN-RPT-0263` | `B2_MDP019_OUTAGE_03` | Diversify `Forwarded:` boilerplate | `Forwarded: Amader block eo...` → `Same obostha amader block eo...` |
| `SYN-RPT-0266` | `B2_MDP019_MAINT_04` | Natural Dhaka neighborhood phrasing | `পল্লবী ১১ নম্বর ব্লক বি তে` → `১১ নম্বর ব্লক বি-তে` |
| `SYN-RPT-0271` | `B2_MDP019_MAINT_04` | Time mismatch (04:10Z = 10:10 AM) & vary `Forwarded:` | `Forwarded: ... notice er somoy shesh kintu pani ashe nai.` → `Share kora notice: ... 4 ghonta supply off thakbe bolechilo, keu ki exact update janen...` |
| `SYN-RPT-0272` | `B2_MDP019_MAINT_04` | Time mismatch (04:22Z = 10:22 AM) & vary `Caller` opening | `Caller asking whether ... extended beyond noon` → `Control-room inquiry: resident checking if scheduled morning pump-station maintenance is still on track to finish by midday.` |
| `SYN-RPT-0273` | `B2_GUL014_ULEAK_05` | Temporal fit at 14:48Z (8:48 PM Dhaka) | `সারারাত পরিষ্কার পানি` → `গত রাত থেকে একটানা পরিষ্কার পানি` |
| `SYN-RPT-0274` | `B2_GUL014_ULEAK_05` | Add gazetteer landmark for non-ambiguous label | `ক্লিনিকের পাশের পিচঢালা গলি` → `বেড়িবাধ ক্লিনিকের পাশের পিচঢালা গলি` |
| `SYN-RPT-0287` | `B2_GUL014_BILL_06` | Diversify `Forwarded:` boilerplate | `Forwarded: Ei masher bill e shobar double-triple amount asche...` → `Amader block er shobar bill e ei mashe double-triple taka asche...` |
| `SYN-RPT-0294` | `B2_DHN003_LOWP_07` | Mixed-script hyphenation | `Jigatola Shankar দিকেও` → `Jigatola-Shankar এর দিকেও` |
| `SYN-RPT-0295` | `B2_DHN003_LOWP_07` | Diversify `Forwarded:` boilerplate | `Forwarded: Amader road eo...` → `Amader goli teo evening theke tap e khali fota fota paani... keu ki complain disilen?` |
| `SYN-RPT-0296` | `B2_DHN003_LOWP_07` | Diversify `Caller reports` opening | `Caller reports severely reduced...` → `Intake log: caller notes severely reduced...` |
| `SYN-RPT-0302` | `B2_DHN003_BILL_08` | Keep `dma_id_hint: null` free of explicit DMA name | `Dhanmondi Lake পাড়ের` → `Kalabagan Lake Circus পাড়ের` |
| `SYN-RPT-0303` | `B2_DHN003_BILL_08` | Diversify `Forwarded:` boilerplate | `Forwarded: Same billing error amar flat eo...` → `Same billing error amader building eo bhai...` |
| `SYN-RPT-0306` | `B2_JTR002_VLEAK_09` | Add gazetteer landmark for non-ambiguous label | `হাসপাতালের গেটের কাছের` → `কদমতলীর হাসপাতালের গেটের কাছের` |
| `SYN-RPT-0307` | `B2_JTR002_VLEAK_09` | Idiomatic Banglish verb | `paani chhotachhuti kortese` → `paani chhitke porche` |
| `SYN-RPT-0311` | `B2_JTR002_VLEAK_09` | Fix noun error & diversify `Forwarded:` | `Forwarded: ... haspatal ghat er samne` → `Urgent share: ... hospital gate er samne` |
| `SYN-RPT-0322` | `B2_MOT012_OUTAGE_11` | Time mismatch (05:32Z = 11:32 AM Dhaka) | `দুপুর গড়ায় গেলো এখনো পানি নাই` → `সকাল 11টা থেকেই হঠাৎ পানি নাই` |
| `SYN-RPT-0324` | `B2_MOT012_OUTAGE_11` | Fix Banglish typo (`bondhu` = friend) | `ek bondhuo pani nai` → `ek binduo pani nai` |
| `SYN-RPT-0327` | `B2_MOT012_OUTAGE_11` | Align start time (`11ta`) & diversify `Forwarded:` | `Forwarded: Commercial block e pani nai dupur theke...` → `Office group share: Commercial block e pani nai 11ta theke, staff ra kosto pacche...` |
| `SYN-RPT-0335` | `B2_MOT012_MAINT_12` | Diversify `Forwarded:` boilerplate | `Forwarded: Shobai kal bikal...` → `Office notice share: Shobai kal bikal... Friday rat e...` |
| `SYN-RPT-0337` | `B2_MDP007_LOWP_13` | Time mismatch (12:52Z = 6:52 PM Dhaka) | `সন্ধ্যা ৭টা থেকে` → `সন্ধ্যা সাড়ে ৬টা থেকে` |
| `SYN-RPT-0343` | `B2_MDP007_LOWP_13` | Diversify `Forwarded:` boilerplate | `Forwarded: Ei block eo...` → `Same hal ei block eo, shondhya theke...` |
| `SYN-RPT-0345` | `B2_MDP019_LOWP_14` | Time mismatch (12:58Z = 6:58 PM Dhaka) | `সন্ধ্যা ৭টার পর থেকে` → `সন্ধ্যা সাড়ে ৬টার পর থেকে` |
| `SYN-RPT-0349` | `B2_MDP019_LOWP_14` | Align cluster start time with `0345` | `after 7:00 PM` → `around 6:30 PM` |
| `SYN-RPT-0351` | `B2_MDP019_LOWP_14` | Align time-of-day & diversify `Forwarded:` | `Forwarded: Amader block eo rat theke...` → `Basha group e pathaiche: Amader block eo shondhya theke...` |
| `SYN-RPT-0359` | `B2_MDP007_QUAL_15` | Fix Banglish typo & diversify `Forwarded:` | `Forwarded: ... kalche gada pani` → `Alert msg: ... kalche ghola pani` |
| `SYN-RPT-0363` | `B2_MDP019_BURST_16` | Natural Bangla phrasing | `পল্লবী 12 সাইডের রাস্তা ফাটে` → `পল্লবী 12 নং সাইডের রাস্তায় পাইপ ফাইটা` |
| `SYN-RPT-0366` | `B2_MDP019_BURST_16` | Fix Banglish typo | `hantu pani` → `hatu pani` |
| `SYN-RPT-0367` | `B2_MDP019_BURST_16` | Diversify `Forwarded:` boilerplate | `Forwarded: Boro pipe burst...` → `Please share: Boro pipe burst...` |
| `SYN-RPT-0369` | `B2_GUL014_VLEAK_17` | Diversify `web_portal` opening | `A street manifold valve joint...` → `Water is steadily spraying onto the sidewalk from a leaking street manifold valve joint...` |
| `SYN-RPT-0373` | `B2_GUL014_VLEAK_17` | Time mismatch (15:02Z = 9:02 PM Dhaka) | `raat bhor paani chhitke porche` → `shondhya theke paani chhitke porche` |
| `SYN-RPT-0374` | `B2_GUL014_VLEAK_17` | Smooth code-mixed phrasing | `Adabor এর ... অনেকদিন না হলেও আজ সন্ধ্যা থেকে heavy leak` → `Adabor প্রাইমারি স্কুল মোড়ের ... আজ সন্ধ্যা থেকে একটানা heavy water leak` |
| `SYN-RPT-0375` | `B2_GUL014_VLEAK_17` | Diversify `Caller reports` opening | `Caller reports steady...` → `Control-room log: steady...` |
| `SYN-RPT-0376` | `B2_GUL014_VLEAK_17` | Diversify `Forwarded:` boilerplate | `Forwarded: School goli r corner e...` → `Para group update: School goli r corner e...` |
| `SYN-RPT-0379` | `B2_DHN003_VLEAK_18` | Diversify `web_portal` opening | `A service manifold valve outside...` → `Outside Dhanmondi Diagnostic Center near Shankar, a split seal on a service manifold valve...` |
| `SYN-RPT-0381` | `B2_DHN003_VLEAK_18` | Add missing active-leak verb | `joint theke sokal porjonto thakle` → `joint theke pani ber hocche, sokal porjonto thakle` |
| `SYN-RPT-0383` | `B2_DHN003_VLEAK_18` | Diversify `Forwarded:` boilerplate | `Forwarded: Clinic r pashe...` → `Same spot: Clinic r pashe...` |
| `SYN-RPT-0392` | `B2_BRD005_ULEAK_19` | Diversify `Forwarded:` boilerplate | `Forwarded: Rat holei ei market rasta...` → `Market group msg: Rat holei ei rasta...` |
| `SYN-RPT-0394` | `B2_MOT012_ULEAK_20` | Idiomatic seepage verb | `পানি উঠে ভেসে থাকসে` → `পানি উঠে ভিজা থাকসে` |
| `SYN-RPT-0399` | `B2_MOT012_ULEAK_20` | Diversify `Forwarded:` boilerplate | `Forwarded: Rasta shukno thakleo rat holei pani ber hoye...` → `Rat holei rasta shukno thakleo amader golite pani ber hoye...` |
| `SYN-RPT-0407` | `B2_UTT011_OUTAGE_21` | Diversify `Forwarded:` boilerplate | `Forwarded: Amader lane eo... shobai call koren.` → `Same prob here: Amader lane eo... shobai WASA te call koren.` |
| `SYN-RPT-0408` | `B2_UTT011_OUTAGE_21` | Diversify `Caller reports` opening | `Caller reports sudden zero...` → `Hotline intake: resident reporting sudden zero...` |
| `SYN-RPT-0415` | `B2_JTR002_OUTAGE_22` | Match `critical_site_type: "hospital"` | `Clinic duty caller` → `Hospital duty staff` |
| `SYN-RPT-0416` | `B2_JTR002_OUTAGE_22` | Diversify `Forwarded:` boilerplate | `Forwarded: Hospital area teo...` → `Alert: Hospital area teo...` |
| `SYN-RPT-0417` | `B2_BRD005_BURST_23` | Time fit (02:28Z = 8:28 AM; window start 8:20 AM) | `সকাল সাড়ে ৮টায়` → `সকাল সোয়া ৮টায়` |
| `SYN-RPT-0418` | `B2_BRD005_BURST_23` | Natural colloquial Dhaka verb | `পাইপ ফাটে` → `পাইপ ফাইটা` |
| `SYN-RPT-0423` | `B2_BRD005_BURST_23` | Diversify `Forwarded:` boilerplate | `Forwarded: Park corner e...` → `Traffic warning: Park corner e...` |
| `SYN-RPT-0425` | `B2_UTT011_BURST_24` | Diversify `web_portal` opening | `A pressurized distribution main near Rajlakshmi...` → `Traffic along the Rajlakshmi service road in Uttara Sector 7 is disrupted after a main distribution pipe burst flooded the lane during morning rush hour.` |
| `SYN-RPT-0427` | `B2_UTT011_BURST_24` | Natural colloquial Dhaka verb | `পাইপ ফাটে` → `পাইপ ফাইটা` |
| `SYN-RPT-0431` | `B2_UTT011_BURST_24` | Diversify `Caller reports` opening | `Caller reports morning water main break...` → `Dispatch intake: morning water main break...` |
| `SYN-RPT-0432` | `B2_UTT011_BURST_24` | Diversify `Forwarded:` boilerplate | `Forwarded: Service road e...` → `Same mor: Service road e...` |
| `SYN-RPT-0439` | `B2_GUL014_HEAT_25` | Diversify `Forwarded:` boilerplate | `Forwarded: Eto gorom e...` → `Same kotha: Eto gorom e...` |
| `SYN-RPT-0441` | `B2_DHN003_HEAT_26` | Keep `dma_id_hint: null` free of explicit DMA name | `Dhanmondi Lake সাইডে` → `Lake Circus সাইডে` |
| `SYN-RPT-0448` | `B2_DHN003_HEAT_26` | Clarify noun & diversify `Forwarded:` | `Forwarded: Aaj beshi gorom... rat e komle abar bhorti hobe` → `Same here: Aaj beshi gorom... rat e gorom komle abar tank bhorti hobe` |
| `SYN-RPT-0450` | `B2_MDP019_HEAT_27` | Idiomatic Dhaka Bangla phrasing | `চাপ পাতলা হইছে, রাস্তায় কোনো ফাটা নাই` → `পানির চাপ কইমা গেছে, কোথাও পাইপ ফাটে নাই` |
| `SYN-RPT-0455` | `B2_MDP019_HEAT_27` | Diversify `Forwarded:` boilerplate | `Forwarded: Gorom beshi...` → `Same case: Gorom beshi...` |
| `SYN-RPT-0456` | `B2_MDP019_HEAT_27` | Diversify `Caller notes` opening | `Caller notes late-afternoon dip...` → `Telephonic check-in: resident notes late-afternoon dip...` |
| `SYN-RPT-0463` | `B2_MDP007_RUMOR_28` | Diversify `Forwarded:` boilerplate | `Forwarded: Shobai druto... shobai share koren!!` → `ALERT!! Shobai druto... post ta share koren!!` |
| `SYN-RPT-0471` | `B2_UTT011_RUMOR_29` | Diversify `Forwarded:` boilerplate | `Forwarded: Ekdom verified news naki...` → `Ekdom verified news bole sobai share kortese...` |
| `SYN-RPT-0472` | `B2_UTT011_RUMOR_29` | Diversify `Caller asking` opening | `Caller asking WASA desk...` → `Verification call: resident asking WASA desk...` |
| `SYN-RPT-0480` | `B2_BRD005_RUMOR_30` | Diversify `Caller seeking` opening | `Caller seeking verification...` → `Public query logged: caller seeking verification...` |
| `HN-027` | Hard Negative Pair | Fix Banglish spelling (`কাদার` vs `kador`) | `kador moto` → `kadar moto` |
| `HN-048` | Hard Negative Pair | Ground `dma_a: "DMA-MDP-007"` explicitly | `Notice onujayi...` → `Mirpur-10 notice onujayi...` |
| `Mirpur-10 Golchottor` | Gazetteer (`DMA-MDP-007`) | Cover colloquial Bangla alias used in Batch 2 | Added `"১০ নম্বর গোলচত্বর"` |
| `Mirpur 11 Block B` | Gazetteer (`DMA-MDP-019`) | Cover Bangla alias used in Batch 2 | Added `"১১ নম্বর ব্লক বি"` |
| `Jigatola & Kalabagan` | Gazetteer (`DMA-DHN-003`) | Cover Lake Circus landmark used in Batch 2 | Added `"লেক সার্কাস"`, `"lake circus"` |

## Validation Result

Ran after the final edit:

```text
python "c:\Users\Abdullah Al Mahmud\Desktop\hack\synthetic_data\validate_citizen_batch.py" "c:\Users\Abdullah Al Mahmud\Desktop\hack\synthetic_data\raw\citizen_reports_batch_02.json"
VALIDATION PASSED: batch=dhaka_nrw_synth_batch_02 clusters=30 messages=240 hard_neg=24 gazetteer=20
```

# Manual Quality Review Log — Batch 3 (`citizen_reports_batch_03.json`)

- **Reviewed file**: [citizen_reports_batch_03.json](file:///c:/Users/Abdullah%20Al%20Mahmud/Desktop/hack/synthetic_data/raw/citizen_reports_batch_03.json)
- **Authoritative spec**: [prompt.txt](file:///c:/Users/Abdullah%20Al%20Mahmud/Desktop/hack/prompt.txt) + `Data_Pack` (`dma_master.csv`, `landmark_gazetteer.csv`, `critical_sites.csv`)
- **Coverage audited line-by-line (lines 1–3939)**:
  - **30 incident clusters** (`B3_JTR002_ULK_01` through `B3_BRD005_BURST_30`)
  - **240 citizen messages** (`SYN-RPT-0481` through `SYN-RPT-0720`)
  - **24 explicit hard negative pairs** (`HN-049` through `HN-072`)
  - **20 gazetteer alias expansions**

## Audit Findings Summary

1. **Authoritative DMA Grounding**: Verified 100% alignment across all 30 clusters, 24 hard negatives, and 20 gazetteer entries. Zero Gulshan leakage in `DMA-GUL-014` (Mohammadpur Beribadh) and zero Mohammadpur leakage in `DMA-MDP-007` (Mirpur-10 Block A).
2. **Guardrails & Privacy**: Confirmed zero PII (no phone numbers, real names, apartment/house numbers, emails, or NIDs), zero punitive/theft claims, and zero `ground_truth_tag` fields.
3. **Bangla/Banglish Grammar & Naturalness Fixes**:
   - Fixed ungrammatical `"ফাটে"` -> `"ফাইটা"` / `"ফেটে"` across colloquial Bangla and mixed posts (`SYN-RPT-0497`, `SYN-RPT-0549`, `SYN-RPT-0713`, `HN-068`) and `"rasta fate"` -> `"pipe fete"` (`SYN-RPT-0500`, `SYN-RPT-0550`).
   - Removed utility jargon from citizen social/WhatsApp messages (`"night flow leak"`, `"acoustic team"`, `"acoustic check"`, `"billing batch"`, `"Night-flow alert"`).
   - Fixed Bangla time-of-day (`"দুপুর ৪টা"` -> `"বিকেল ৪টা"`), timestamp-duration mismatches (`"for two hours"` at 6:41–6:59 AM after 6:00 AM drop), and Banglish spelling typos (`"rodh"` -> `"rod"`, `"chire chire"` -> `"finki diye"`).
4. **Cross-Cluster Template De-duplication**: Rewrote verbatim copy-pasted template swaps in the four same-symptom/different-DMA cluster pairs (`B3_DHN003_LOWP_14` vs `B3_GUL014_LOWP_13`, `B3_BRD005_QUAL_16` vs `B3_JTR002_QUAL_15`, `B3_MDP019_OUT_18` vs `B3_MOT012_OUT_17`, `B3_GUL014_VJL_20` vs `B3_UTT011_VJL_19`) while preserving matching symptom and time cues.
5. **Metadata & Ambiguity Alignment**: Corrected `SYN-RPT-0492` `true_lang` (`"banglish"` -> `"en"`), converted `SYN-RPT-0515` to genuine code-mixed Banglish SMS, and grounded non-ambiguous landmark-only messages (`SYN-RPT-0500`, `SYN-RPT-0510`, `SYN-RPT-0526`, `SYN-RPT-0531`, `SYN-RPT-0582`, `SYN-RPT-0670`, `SYN-RPT-0710`) with DMA-specific street/block aliases while keeping `dma_id_hint: null`.

## Modified Items Log (67 Messages + 2 Hard Negatives)

### Cluster `B3_JTR002_ULK_01` (`DMA-JTR-002`)
- `SYN-RPT-0484`: `"since early night hours."` -> `"since late last night."` (natural morning report wording).
- `SYN-RPT-0486`: `"স্বচ্ছ পানি নামতেসে"` -> `"পরিষ্কার পানি গড়ায়ে পড়তেসে"` (natural colloquial Dhaka Bangla).
- `SYN-RPT-0487`: `"asphalt এর নিচ থেকে night flow leak হচ্ছে, clean water drain এ যাচ্ছে।"` -> `"পাকা রাস্তার নিচ থেকে রাত থেকেই clean water বের হয়ে drain এ যাচ্ছে, বৃষ্টিও তো হয় নাই।"` (removed `"night flow"` jargon).

### Cluster `B3_JTR002_BILL_02` (`DMA-JTR-002`)
- `SYN-RPT-0492`: `true_lang: "banglish"` -> `"en"` (matches English shorthand SMS `"jatrabri hosp side bill double meter check pls"`).
- `SYN-RPT-0494`: `"billing batch jump"` -> `"monthly bill jump"` (natural intake wording).

### Cluster `B3_DHN003_BURST_03` (`DMA-DHN-003`)
- `SYN-RPT-0497`: `"মেইন লাইন ফাটে রাস্তা পুরো ডুবে গেছে ভাই 🚨"` -> `"মেইন লাইন ফাইটা পুরা রাস্তা ডুইবা গেছে ভাই 🚨"` (grammar + Dhaka colloquial tone).
- `SYN-RPT-0500`: `"Diagnostic center er gate er kache rasta fete..."` -> `"Road 27 er diagnostic center er gate er kache pipe fete..."` (fixed `rasta fete` + anchored non-ambiguous landmark to `Road 27`).

### Cluster `B3_DHN003_MAINT_04` (`DMA-DHN-003`)
- `SYN-RPT-0508`: `"দুপুর ৪টার পর"` -> `"বিকেল ৪টার পর"` (correct Bangla period for 4 PM).
- `SYN-RPT-0510`: `"Diagnostic center এর পাশে..."` -> `"Road 27 এর diagnostic center এর পাশে..."` (anchored `is_location_ambiguous: false` to Road 27).

### Cluster `B3_GUL014_LOWP_05` (`DMA-GUL-014`)
- `SYN-RPT-0515`: `"mdpur beribadh school lane low presar since 6am"` -> `"mdpur beribadh school goli presar kom 6am theke"` (authentic Banglish SMS matching `true_lang: "banglish"`).

### Cluster `B3_GUL014_QUAL_06` (`DMA-GUL-014`)
- `SYN-RPT-0522`: `"বাচ্চাদের স্কুলের পানি খাওয়ানো"` -> `"স্কুলের বাচ্চাদের পানি খাওয়ানো"` (natural Bangla word order).
- `SYN-RPT-0526`: `"School gate er side এ..."` -> `"Beribad primary school gate er side এ..."` (anchored `is_location_ambiguous: false` to Beribadh school).

### Cluster `B3_MDP007_ULK_07` (`DMA-MDP-007`)
- `SYN-RPT-0531`: `"High school mor er samne..."` -> `"Block A high school mor er samne..."` (anchored `is_location_ambiguous: false` to Block A).
- `SYN-RPT-0534`: `"নীরবে পানি উঠতেসে"` -> `"একটানা পানি চুইয়ে উঠতেসে"` (replaced literary `"নীরবে"`).
- `SYN-RPT-0536`: `"acoustic team pathan"` -> `"WASA r lok pathay check koren"` (removed engineering jargon from WhatsApp message).

### Cluster `B3_MDP007_BILL_08` (`DMA-MDP-007`)
- `SYN-RPT-0543`: `"billing batch review requested."` -> `"bill audit requested."` (natural intake wording).

### Cluster `B3_MOT012_BURST_09` (`DMA-MOT-012`)
- `SYN-RPT-0549`: `"পাইপ ফাটে এক হাঁটু"` -> `"পাইপ ফাইটা এক হাঁটু"` (fixed Bangla grammar).
- `SYN-RPT-0550`: `"rasta fate pani ber hocche"` -> `"rastar pipe fete pani ber hocche"` (fixed `"rasta fate"`).

### Cluster `B3_MOT012_MAINT_10` (`DMA-MOT-012`)
- `SYN-RPT-0555`: `"resume hobe kobe?"` -> `"resume hobe kokhon?"` (same-day time inquiry).
- `SYN-RPT-0558`: `"অফিস টাইমে কি..."` -> `"অফিস ছুটির আগেই কি..."` (aligned with 4:02 PM local timestamp).

### Cluster `B3_UTT011_LOWP_11` (`DMA-UTT-011`)
- `SYN-RPT-0567`: `"Caller reports very weak trickle flow... pump booster..."` -> `"Resident on phone notes very weak trickle flow... booster pump..."` (varied repetitive `"Caller reports"` opening).

### Cluster `B3_UTT011_QUAL_12` (`DMA-UTT-011`)
- `SYN-RPT-0576`: `"kacha gondho"` -> `"baje gondho"` (idiomatic Banglish odor phrasing).

### Cluster `B3_GUL014_LOWP_13` (`DMA-GUL-014`)
- `SYN-RPT-0578`: `"for two hours."` -> `"for nearly an hour."` (fixed duration relative to 6:59 AM timestamp after 6:00 AM drop).
- `SYN-RPT-0579`: `"ekdom chikon hoye ashche"` -> `"ekdom sutar moto ashtese"` (idiomatic Dhaka Banglish).
- `SYN-RPT-0581`: `"সকাল ৬টার পর থেইকা"` -> `"সকাল ৬টার পর থেকেই"` (smoother Dhaka colloquial).
- `SYN-RPT-0582`: `"Community clinic এর সামনে সকাল 6am থেকে"` -> `"Bosila community clinic এর সামনে 6am থেকে"` (removed redundant `সকাল 6am` + anchored landmark in Bosila).

### Cluster `B3_DHN003_LOWP_14` (`DMA-DHN-003`) — De-duplicated vs `B3_GUL014_LOWP_13`
- `SYN-RPT-0585`: Rephrased English complaint from `"Tap pressure along..."` to `"Since 6:00 AM today, water pressure along Satmasjid Road near Jigatola in Dhanmondi has dropped sharply, leaving ground-floor outlets barely trickling."` (also removed invalid `"for two hours"` at 6:41 AM).
- `SYN-RPT-0586`: Rewrote Bangla hotline template (`"অতি ক্ষীণ ধারায় পানি পড়ছে..."` -> `"সকাল ৬টা থেকেই পানির চাপ খুব কম, কল খুললে সরু ধারায় পানি আসছে এবং ট্যাংক ভরছে না।"`).
- `SYN-RPT-0587`: Rewrote Banglish Facebook template (`"Jigatola mor ar Satmosjid side e vor 6ta theke tap er paani ekdom sutar moto portese, motor chalayeo lav hocche na."`).
- `SYN-RPT-0588`: Varied SMS fragment (`"tap trickle 6am"` -> `"very weak tap since 6am"`).
- `SYN-RPT-0589`: Rewrote colloquial Bangla WhatsApp message (`"জিগাতলা বাসস্ট্যান্ডের ভেতরের গলিতে সকাল ৬টার পর থেকে কলের পানির জোর একদমই নাই, নিচতলার লাইনেও পানি উঠতেসে না।"`).
- `SYN-RPT-0590`: Fixed `"সকাল 6am"` -> `"সকাল ৬টা"` and varied phrasing (`"overhead tank একদমই খালি পড়ে আছে।"`).
- `SYN-RPT-0591`: Varied call-center opening (`"Caller reports..."` -> `"Hotline intake: 6am sharp pressure drop..."`).
- `SYN-RPT-0592`: Varied Banglish follow-up (`"Amader goli teo 6am theke ekdom kom pani ashche, karor reserve tank e pani jome nai"`).

### Cluster `B3_BRD005_QUAL_16` (`DMA-BRD-005`) — De-duplicated vs `B3_JTR002_QUAL_15`
- `SYN-RPT-0601`: Rewrote verbatim English template (`"Since early morning, households and shops along Johnson Road and Nawabpur have been receiving murky reddish-brown tap water carrying a strong foul odor."`).
- `SYN-RPT-0602`: Rewrote Standard Bangla hotline template (`"জনসন রোড ও নবাবপুর এলাকায় আজ ভোর থেকেই কলের পানিতে কাদাটে রং ও তীব্র দুর্গন্ধ পাওয়া যাচ্ছে, গৃহস্থালির কাজে ব্যবহার করা যাচ্ছে না।"`).
- `SYN-RPT-0603`: Rewrote Banglish Facebook template (`"Nawabpur mor er dike vor theke kacha drain er gondho ola mayla pani ashtese tap diye!!"`).
- `SYN-RPT-0605`: Varied SMS fragment (`"brown smelly tap water"` -> `"dirty foul odor tap water"`).
- `SYN-RPT-0606`: Rewrote colloquial Bangla WhatsApp template (and removed duplicate `😡` emoji).
- `SYN-RPT-0607`: Rewrote mixed social post (`"Nawabpur গলিতে ভোর থেকে muddy color এর pani আর গন্ধ বের হচ্ছে, মনে হয় ড্রেনের লাইন মিশে গেছে।"`).
- `SYN-RPT-0608`: Rewrote WhatsApp follow-up (`"Same obostha amader market lane eo, tap e nongra pani ar baje smell ashche vor theke!"`).

### Cluster `B3_MOT012_OUT_17` (`DMA-MOT-012`)
- `SYN-RPT-0613`: `"একদম শূন্য সাপ্লাই ভাই"` -> `"পানি একদমই বন্ধ ভাই"` (natural Dhaka phrasing).
- `SYN-RPT-0616`: `"emergency bowser lagbe!"` -> `"WASA r panir gari lagbe!"` (local Dhaka phrasing).

### Cluster `B3_MDP019_OUT_18` (`DMA-MDP-019`) — De-duplicated vs `B3_MOT012_OUT_17`
- `SYN-RPT-0617`: Rewrote verbatim English template (`"Residential blocks along Pallabi and Kalshi Road in Mirpur-12 have had zero water supply for 14 consecutive hours, leaving household taps completely dry."`).
- `SYN-RPT-0618`: Rewrote Standard Bangla hotline template (`"মিরপুর-১২ পল্লবী ও কালশী রোড এলাকায় টানা ১৪ ঘণ্টা যাবৎ পানির সরবরাহ সম্পূর্ণ বন্ধ রয়েছে, বাসাবাড়ির সব কল শুকিয়ে আছে।"`).
- `SYN-RPT-0619`: Rewrote Banglish Facebook template (`"Palabi ar Kalshi road er dike kal rait theke 14 ghonta par hoye gelo, line e ek fota pani o ashche na!"`).
- `SYN-RPT-0620`: Varied SMS fragment (`"zero water 14 hours dry"` -> `"no supply since 14hrs"`).
- `SYN-RPT-0621`: Rewrote colloquial Bangla WhatsApp template (`"পল্লবী কালশী মোড়ের ভেতরের বাসায় কাল রাত থেকে ট্যাপে এক ফোঁটা পানিও পড়তেসে না, রান্নাবান্না সব আটকায় গেসে 😡"`).
- `SYN-RPT-0622`: Rewrote mixed social post (`"Kalshi Road এর অনেকগুলো বাড়িতে গত 14 hours যাবৎ no water, কোনো মাইকিং বা আগে থেকে জানানো ছাড়াই লাইন dry."`).
- `SYN-RPT-0624`: Varied forward phrasing and fixed `"janay"` -> `"janan"`.

### Cluster `B3_UTT011_VJL_19` (`DMA-UTT-011`)
- `SYN-RPT-0627`: `"chire chire pani ber hocche"` -> `"finki diye pani chhitke ber hocche"` (fixed unnatural `"chire chire"`).

### Cluster `B3_GUL014_VJL_20` (`DMA-GUL-014`) — De-duplicated vs `B3_UTT011_VJL_19`
- `SYN-RPT-0633`: Rewrote verbatim English template (`"A roadside gate-valve joint near the Tajmahal Road and Town Hall crossing in Mohammadpur has been spraying pressurized water across the pedestrian walkway."`).
- `SYN-RPT-0634`: Rewrote Standard Bangla hotline template (`"মোহাম্মদপুর তাজমহল রোড ও টাউন হল সংযোগস্থলে রাস্তার পাশের ভালভের সংযোগ থেকে অবিরাম পানি ছিটকে পড়ছে।"`).
- `SYN-RPT-0636`: Rewrote Banglish Facebook template (`"Tajmahal road ar Town Hall mor er valve chamber er faka diye jore pani chhitke ber hocche!"`).
- `SYN-RPT-0637`: Rewrote colloquial Bangla WhatsApp template (and removed duplicate `💧` emoji).
- `SYN-RPT-0638`: Rewrote mixed social post (`"Town Hall মোড়ের পাশের street valve joint আলগা হয়ে একটানা water waste হচ্ছে, মেরামত করা দরকার।"`).

### Cluster `B3_MDP007_HEAT_21` (`DMA-MDP-007`)
- `SYN-RPT-0646`: `"38°C heatwave demand এর জন্য"` -> `"প্রচণ্ড গরমে (38°C) একসাথে সবার demand বেড়ে যাওয়ায়"` (more natural mixed social phrasing).
- `SYN-RPT-0647`: `"Caller reports predictable afternoon..."` -> `"Control desk log: recurring afternoon..."` (varied `"Caller reports"` opening).
- `SYN-RPT-0648`: `"kora rodh"` -> `"kora rod"` (fixed Banglish typo).

### Cluster `B3_MDP019_ULK_22` (`DMA-MDP-019`)
- `SYN-RPT-0653`: `"Steady night-flow seepage"` -> `"Steady overnight seepage"` (removed technical jargon from citizen web portal post).
- `SYN-RPT-0655`: Rewrote `"Raat 3ta baje রাস্তায়..."` -> `"গভীর রাতে রাস্তায় হঠাৎ দেখি dry weather এর মধ্যেও clean water চুইয়ে পড়ছে, মাটির নিচে pipe leak হইসে নিশ্চিত।"` (broke repeated opening with `SYN-RPT-0535`).
- `SYN-RPT-0656`: `"acoustic check dorkar"` -> `"WASA r lok pathay check kora dorkar"` (removed specialist jargon).

### Cluster `B3_DHN003_ULK_24` (`DMA-DHN-003`)
- `SYN-RPT-0667`: `"vije pani ber hocche"` -> `"pich vije pani ber hocche"` (fixed missing noun).
- `SYN-RPT-0670`: `"Lake road এর পাশে"` -> `"Shankar lake road এর পাশে"` (grounded `is_location_ambiguous: false` unambiguously in `DMA-DHN-003`).

### Cluster `B3_MOT012_ULK_26` (`DMA-MOT-012`)
- `SYN-RPT-0681`: `"Night-flow alert:"` -> `"Night shift log:"` (more natural call-center phrasing).

### Cluster `B3_JTR002_HEAT_29` (`DMA-JTR-002`)
- `SYN-RPT-0710`: `"Hospital gate এর পাশে"` -> `"Dholaipar hospital gate এর পাশে"` (grounded `is_location_ambiguous: false` unambiguously in `DMA-JTR-002`).

### Cluster `B3_BRD005_BURST_30` (`DMA-BRD-005`)
- `SYN-RPT-0713`: `"মেইন পাইপ ফাটে"` -> `"মেইন পাইপ ফাইটা"` (fixed Bangla grammar).

### Explicit Hard Negative Pairs (`explicit_hard_negative_pairs`)
- `HN-062`: `"39C rodh ar gorom"` -> `"39C rod ar gorom"` and `"asphalted rasta"` -> `"paka rasta"`.
- `HN-068`: `"sub-main pipe ফাটে"` -> `"sub-main pipe ফেটে"`.

## Validation Result

Ran `python "c:\Users\Abdullah Al Mahmud\Desktop\hack\synthetic_data\validate_citizen_batch.py" "c:\Users\Abdullah Al Mahmud\Desktop\hack\synthetic_data\raw\citizen_reports_batch_03.json"`:
```
VALIDATION PASSED: batch=dhaka_nrw_synth_batch_03 clusters=30 messages=240 hard_neg=24 gazetteer=20
```

# Manual Quality Review Log — Batch 5 (`citizen_reports_batch_05.json`)

- **Reviewed file**: [citizen_reports_batch_05.json](file:///c:/Users/Abdullah%20Al%20Mahmud/Desktop/hack/synthetic_data/raw/citizen_reports_batch_05.json)
- **Authoritative spec**: [prompt.txt](file:///c:/Users/Abdullah%20Al%20Mahmud/Desktop/hack/prompt.txt) + `Data_Pack` (`dma_master.csv`, `landmark_gazetteer.csv`, `critical_sites.csv`)
- **Coverage audited line-by-line (lines 1–3936 across 6 sequential reads)**:
  - **30 incident clusters** (`B5_GUL014_BURST_01` through `B5_MDP019_VIRAL_30`)
  - **240 citizen messages** (`SYN-RPT-0961` through `SYN-RPT-1200`)
  - **24 explicit hard negative pairs** (`HN-097` through `HN-120`)
  - **20 gazetteer alias expansions**

## Audit Findings Summary

1. **Authoritative DMA Grounding & Geographic Accuracy**: Verified all 30 clusters, 24 hard negatives, and 20 gazetteer entries against the authoritative `Data_Pack` DMA mappings. Confirmed zero Gulshan leakage in `DMA-GUL-014` (Mohammadpur Beribadh) and zero Mohammadpur leakage in `DMA-MDP-007` (Mirpur-10 Block A). Fixed an inaccurate landmark reference on Satmasjid Road (`"satmasjid rd mazar mor"` -> `"satmasjid rd clinic goli"` in `SYN-RPT-0988`), replaced non-existent `"bike lane"` on Kalshi Road with `"curbside"` (`SYN-RPT-1077`), anchored generic non-ambiguous landmark mentions (`SYN-RPT-0995`, `0998`, `1002`, `1005`, `1014`, `1070`, `1086`, `1146`, `1158`), and removed explicit DMA hints from landmark-only / ambiguous messages (`SYN-RPT-0968`, `0996`, `1076`).
2. **Guardrails & Privacy**: Confirmed zero PII (no phone numbers, real human names, flat/house numbers, emails, or NIDs), zero punitive/theft accusations, and zero `ground_truth_tag` fields.
3. **Bangla / Banglish Naturalness, Timestamps & Jargon Removal**:
   - Fixed awkward/ungrammatical Banglish and Bangla: `"fate"` -> `"fete"` (`SYN-RPT-0964`, `1087`, `1151`), `"talaye"` -> `"tolaye"` (`0967`), `"pani te bhase jaitese"` -> `"pani te tolaye jaitese"` / `"rasta pani te dube jaitese"` (`0964`, `1084`), `"fisfis kore"` -> `"chirchir kore"` (`0977`), `"suita suita panee"` -> `"chikon shutar moto panee"` (`1011`), `"pani firtese"` -> `"pani upche porse"` (`1079`), `"panee chhitse"` -> `"panee chhitkaitese"` (`1047`, `1073`, `HN-104`), `"চুলার মতো ধিমে পানি"` -> `"চিকন সুতার মতো পানি"` (`1154`), `"চাপ পাতলা হয়া যায়"` -> `"পানির চাপ একেবারে কইমা যায়"` (`1123`), `"তিন দিন ধরে"` -> `"আগামী তিন দিন"` (`1185`), `"কোনো রাস্তায় লিক নেই"` -> `"রাস্তায় কোনো লিক নেই"` (`HN-112.text_a`), and `"ভাল্বের নাট থাইকা ... ভালো পানি ড্রেনে গড়ায়"` -> `"ভাল্ভের গোড়া থাইকা ... পরিষ্কার পানি ড্রেনে চইলা"` (`0980`).
   - Removed leaked prompt/engineering jargon from citizen and operator texts: `"October batch"` / `"billing batch"` / `"invoice batch"` / `"bill batch"` (`SYN-RPT-0974`, `0976`, `1034`, `1037`, `1038`, `1040`, `1054`, `HN-113.text_a`), `"acoustic whistling"` / `"acoustic check"` / `"acoustic survey"` (`SYN-RPT-0993`, `1000`, `1029`, `1090`, `1096`), `"দোলাইপাড় ফিডারে"` (`SYN-RPT-1018`), `"turbid"` on Facebook (`0990`), and `"bowser"` (`1167`).
   - Fixed timestamp/calendar realism: `SYN-RPT-1169` at `09:53:00Z` (3:53 PM Dhaka) changed `"আজ বিকাল ৪টায়"` to `"বিকাল সাড়ে ৩টা থেকে"`; `SYN-RPT-0962` (Saturday Oct 25) replaced `"বাচ্চারা স্কুলে ঢুকতে পারতেসে না"` with `"রাস্তা দিয়া কেউ হাঁটাচলাই করতে পারতেসে না"`; and fixed `"silent ... accompanied by faint metallic pipe hiss"` contradiction in `SYN-RPT-1032`.
   - Verified all Standard Bangla (`bn`) hotline messages use Bangla numerals only.
4. **Cross-Cluster Template De-duplication & Variety**:
   - Rewrote verbatim copy-pasted sentence skeletons across `same_symptom_diff_dma` and `confusable_neighbor_dma` pairs: `B5_BRD005_LOWP_13` vs `B5_JTR002_LOWP_07`, `B5_MDP019_UNDER_17` vs `B5_MDP007_UNDER_05`, `B5_MOT012_OUTAGE_19` vs `B5_BRD005_OUTAGE_18`, `B5_MDP019_HEAT_21` vs `B5_MDP007_HEAT_20`, `B5_JTR002_QUAL_22` vs `B5_DHN003_QUAL_04`, and `B5_UTT011_MAINT_23` vs `B5_MDP007_MAINT_06`, plus diversified `B5_DHN003_BURST_16`, `B5_BRD005_VIRAL_29`, and `B5_MDP019_VIRAL_30`.
   - Diversified repetitive `"Same problem..."` / `"Same ekhaneo..."` WhatsApp openings and repetitive `"Caller reports..."` / `"Caller asking..."` call-center openings.
5. **Metadata & `true_lang` Consistency**:
   - Fixed 14 `true_lang: "banglish"` SMS fragments whose original text contained only English words (`SYN-RPT-0963`, `0981`, `1005`, `1012`, `1028`, `1041`, `1052`, `1061`, `1076`, `1109`, `1133`, `1141`, `1156`, `1172`) by rewriting them into natural Romanized Banglish shorthand.
   - Confirmed every cluster maintains the exact 3 `dma_id_hint` present / 3 landmark-only (`dma_id_hint: null, is_location_ambiguous: false`) / 2 ambiguous (`dma_id_hint: null, is_location_ambiguous: true`) split and 1–2 valid intra-cluster `explicit_duplicate_of` links.

## Modified Items Log (124 Messages across 29 Clusters + 5 Hard Negative Pairs)

- **`B5_GUL014_BURST_01` (`DMA-GUL-014`)**:
  - `SYN-RPT-0962`: `"বাচ্চারা স্কুলে ঢুকতে পারতেসে না!"` -> `"রাস্তা দিয়া কেউ হাঁটাচলাই করতে পারতেসে না!"` (Saturday Oct 25 realism).
  - `SYN-RPT-0963`: `"mdpur beribad primary school gate pipe burst road flooded"` -> `"mdpur beribad primary school gate pipe fete rasta dube gese"` (matches `true_lang: "banglish"`).
  - `SYN-RPT-0964`: `"main line fate ... pani te bhase jaitese"` -> `"main line fete ... pani te tolaye jaitese"`.
  - `SYN-RPT-0967`: `"sob talaye gese"` -> `"sob tolaye gese"`.
  - `SYN-RPT-0968`: Removed `"along embankment lane"` from ambiguous call-center log (`"local resident reports high-pressure main break outside nearby primary school gate; standing water blocking roadside entrance."`).
- **`B5_GUL014_BILL_02` (`DMA-GUL-014`)**:
  - `SYN-RPT-0974`: `"October batch এ"` -> `"অক্টোবর মাসে"` (removed billing batch jargon).
  - `SYN-RPT-0975`: Replaced `"Same problem amader block eo!!"` opening with `"Amader flat er kagojeo eibar bill digun ashche, bashay kono pani noshto ba leak nai toh!"`.
  - `SYN-RPT-0976`: `"October billing batch increase"` -> `"October water bill increase"`.
- **`B5_DHN003_VALVE_03` (`DMA-DHN-003`)**:
  - `SYN-RPT-0977`: `"sluice vhalve flange ... fisfis kore"` -> `"rasta r valve er joint ... chirchir kore"`.
  - `SYN-RPT-0980`: `"ভাল্বের নাট থাইকা ... ভালো পানি ড্রেনে গড়ায় যাইতেসে"` -> `"ভাল্ভের গোড়া থাইকা ... পরিষ্কার পানি ড্রেনে চইলা যাইতেসে"`.
  - `SYN-RPT-0981`: `"dhanmndi 27 diagnostic center valve flange continuous leak"` -> `"dhanmndi 27 diagnostic clinic valve joint diye panee porse"` (Banglish SMS).
- **`B5_DHN003_QUAL_04` (`DMA-DHN-003`)**:
  - `SYN-RPT-0985`: `"মাটি গন্ধওয়ালা"` -> `"মাটির গন্ধওয়ালা"`.
  - `SYN-RPT-0988`: `"satmasjid rd mazar mor"` -> `"satmasjid rd clinic goli"` (accurate Dhanmondi landmark).
  - `SYN-RPT-0990`: `"turbid আর smell"` -> `"muddy আর বাজে smell"`.
  - `SYN-RPT-0991`: Replaced `"Same ekhaneo..."` opening and `"pacha"` -> `"pocha"`.
- **`B5_MDP007_UNDER_05` (`DMA-MDP-007`)**:
  - `SYN-RPT-0993`: `"acoustic whistling"` -> `"sharp pipe whistling"`.
  - `SYN-RPT-0995`: Anchored `"হাই স্কুল রোডের"` -> `"ফল মার্কেট হাই স্কুলের"` and refined `"সাদা পানি চুঁইয়া নামতেসে গা"` -> `"ঠান্ডা পরিষ্কার পানি চুঁইয়া বের হইতেসে"`.
  - `SYN-RPT-0996`: Removed explicit `"mirpr 10"` from `dma_id_hint: null` text (`"fol potti theke high school mor..."`) and fixed `"weathere o"` -> `"weather eo"`.
  - `SYN-RPT-0998`: Anchored `"near the high school boundary"` -> `"near the Fire Service lane high school boundary"`.
  - `SYN-RPT-0999`: `"dry night এও ... whistling sound পাওয়া যাচ্ছে"` -> `"dry রাতের বেলাও ... pipe এর whistling sound শোনা যাচ্ছে"`.
  - `SYN-RPT-1000`: `"acoustic check lagbe"` -> `"WASA er lok ese check kora lagbe"`.
- **`B5_MDP007_MAINT_06` (`DMA-MDP-007`)**:
  - `SYN-RPT-1002`: Anchored `"হাই স্কুলের গেটে"` -> `"ফায়ার সার্ভিস গলির হাই স্কুলের গেটে"`.
  - `SYN-RPT-1005`: `"high ishkul goli scheduled valve flush ends when?"` -> `"fol potti high ishkul goli miking line wash kokhon ses?"` (Banglish SMS + anchored).
  - `SYN-RPT-1007`: `"chalbe boleche"` -> `"chalu korbe boleche"`.
- **`B5_JTR002_LOWP_07` (`DMA-JTR-002`)**:
  - `SYN-RPT-1011`: `"suita suita panee"` -> `"chikon shutar moto panee"`.
  - `SYN-RPT-1012`: `"jatrabri hospital dholaipar low pressure since 6am"` -> `"jatrabri hospital dholaipar 6am theke presar nai"` (Banglish SMS).
  - `SYN-RPT-1014`: Anchored `"General Hospital"` -> `"Dholaipar General Hospital"`.
  - `SYN-RPT-1015`: Replaced `"Same problem amader ward eo!!"` with `"Bhai amader lane eo same obostha!!"`.
- **`B5_JTR002_MAINT_08` (`DMA-JTR-002`)**:
  - `SYN-RPT-1018`: `"দোলাইপাড় ফিডারে"` -> `"দোলাইপাড় এলাকায়"` (removed utility jargon).
  - `SYN-RPT-1019`: `"মেইনটেনেন্সের লাইনে কাজ চলবে, তার আগে ছাড়বে কি?"` -> `"মেইনটেন্যান্সের কাজ চলবে, তার আগে পানি ছাড়বে কি?"`.
  - `SYN-RPT-1020`: `"pump desilting kaj"` -> `"pump porishkar er kaj"`.
  - `SYN-RPT-1021`: `"pump desilting over at 2pm?"` -> `"pump cleaning done by 2pm?"`.
  - `SYN-RPT-1023`: `"chalbe"` -> `"cholbe"`.
- **`B5_MOT012_UNDER_09` (`DMA-MOT-012`)**:
  - `SYN-RPT-1028`: `"motijil dilkusha night dry pavement clean seepage sound"` -> `"motijil dilkusha shukna footpat diye ratre thanda panee uthtese"` (Banglish SMS).
  - `SYN-RPT-1029`: `"acoustic whistling"` -> `"pipe whistling"`.
  - `SYN-RPT-1032`: `"silent pre-dawn seepage ... metallic pipe hiss"` -> `"unexplained pre-dawn seepage ... metallic pipe hiss"`.
- **`B5_MOT012_BILL_10` (`DMA-MOT-012`)**:
  - `SYN-RPT-1034`, `1037`, `1038`, `1040`: Removed `"বিলিং ব্যাচে"` / `"bill batch"` / `"billing batch"` / `"invoice batch"` jargon.
  - `SYN-RPT-1036`: `"ashce"` -> `"ashche"`.
  - `SYN-RPT-1039`: Replaced `"Same ekhaneo..."` opening with `"Pasher office eo..."`.
- **`B5_UTT011_VALVE_11` (`DMA-UTT-011`)**:
  - `SYN-RPT-1041`: `"uttra sec 7 azampur railgate valve joint leaking clean water"` -> `"uttra sec 7 azampur railgate valve joint diye panee porse"` (Banglish SMS).
  - `SYN-RPT-1044`: `"hauj bilding dike"` -> `"hauj bilding er dike"`.
  - `SYN-RPT-1047`: `"panee chhitse"` -> `"panee chhitkaitese"`.
- **`B5_UTT011_BILL_12` (`DMA-UTT-011`)**:
  - `SYN-RPT-1051`: `"ashce kono meter read charai"` -> `"ashche kono meter reading charai"`.
  - `SYN-RPT-1052`: `"uttra sec 7 house building oct bill double error"` -> `"uttra sec 7 house building oct panir bill digun ashche"` (Banglish SMS).
  - `SYN-RPT-1054`: `"October batch এ water invoice"` -> `"অক্টোবর মাসে water bill"`.
- **`B5_BRD005_LOWP_13` (`DMA-BRD-005`) — De-duplicated vs `B5_JTR002_LOWP_07`**:
  - `SYN-RPT-1057`–`1064`: Rewrote all 8 messages to remove verbatim copied templates from `B5_JTR002_LOWP_07`, fixed `"suita suita"` in `1060`, converted `1061` to genuine Banglish SMS, and preserved 6 AM low-pressure symptoms along Johnson Road & Ray Shaheb Bazar.
- **`B5_BRD005_QUAL_14` (`DMA-BRD-005`)**:
  - `SYN-RPT-1067`: `"jonson rd victoria park corner ... zong ... ashe"` -> `"victoria park mor er dike ... jong ... ashche"`.
  - `SYN-RPT-1070`: Anchored `"Court মোড়ের"` -> `"রায়সাহেব বাজার Court মোড়ের"`.
  - `SYN-RPT-1072`: Varied `"Caller complains of..."` call-center opening.
- **`B5_MDP019_VALVE_15` (`DMA-MDP-019`)**:
  - `SYN-RPT-1073`: `"panee chhitse"` -> `"panee chhitkaitese"`.
  - `SYN-RPT-1076`: `"pallabi kalshi rd blk b valve chamber leaking badly"` -> `"kalshi balur math blk b valve chamber pani porse"` (Banglish SMS + landmark-only).
  - `SYN-RPT-1077`: `"along the bike lane"` -> `"along the curbside"`.
  - `SYN-RPT-1079`: `"pani firtese"` -> `"pani upche porse"`.
- **`B5_DHN003_BURST_16` (`DMA-DHN-003`)**:
  - `SYN-RPT-1081`: Diversified English opening vs `SYN-RPT-0965`.
  - `SYN-RPT-1084`: `"pani bhase jaitese"` -> `"rasta pani te dube jaitese"`.
  - `SYN-RPT-1086`: Anchored `"Lake walkway মোড়ে"` -> `"Kalabagan Lake walkway মোড়ে"` and `"পুরো lane underwater"` -> `"পুরো রাস্তা তলিয়ে গেছে"`.
  - `SYN-RPT-1087`: `"main line fate"` -> `"main line fete"`.
- **`B5_MDP019_UNDER_17` (`DMA-MDP-019`) — De-duplicated vs `B5_MDP007_UNDER_05`**:
  - `SYN-RPT-1089`–`1096`: Rewrote all 8 messages to remove verbatim copied templates from `B5_MDP007_UNDER_05` and removed `"acoustic"` / `"acoustic survey"` jargon in `1090` and `1096`.
- **`B5_BRD005_OUTAGE_18` (`DMA-BRD-005`)**:
  - `SYN-RPT-1103`: Replaced `"Same ekhaneo bhai!!"` opening with `"Bhai amader pasher lane eo..."`.
- **`B5_MOT012_OUTAGE_19` (`DMA-MOT-012`) — De-duplicated vs `B5_BRD005_OUTAGE_18`**:
  - `SYN-RPT-1105`, `1106`, `1108`, `1109`, `1110`, `1111`, `1112`: Rewrote templated messages away from `B5_BRD005_OUTAGE_18`, converted `1109` to genuine Banglish SMS, and aligned `1111` (`"kal rat"` -> `"kal shondha"`).
- **`B5_MDP007_HEAT_20` (`DMA-MDP-007`)**:
  - `SYN-RPT-1119`: `"pani tanche kom"` -> `"motor e pani tane kom"`.
- **`B5_MDP019_HEAT_21` (`DMA-MDP-019`) — De-duplicated vs `B5_MDP007_HEAT_20`**:
  - `SYN-RPT-1121`–`1128`: Rewrote all 8 messages to eliminate copied templates from `B5_MDP007_HEAT_20` and fixed `"চাপ পাতলা হয়া যায়"` -> `"পানির চাপ একেবারে কইমা যায়"` (`1123`).
- **`B5_JTR002_QUAL_22` (`DMA-JTR-002`) — De-duplicated vs `B5_DHN003_QUAL_04`**:
  - `SYN-RPT-1129`–`1134`: Rewrote 6 templated messages away from `B5_DHN003_QUAL_04`, anchored `"মাদ্রাসা রোডে"` -> `"শনির আখড়া মাদ্রাসা রোডে"` (`1134`), and converted `1133` to genuine Banglish SMS.
- **`B5_UTT011_MAINT_23` (`DMA-UTT-011`) — De-duplicated vs `B5_MDP007_MAINT_06`**:
  - `SYN-RPT-1137`–`1143`: Rewrote 7 templated messages away from `B5_MDP007_MAINT_06`, converted `1141` to genuine Banglish SMS, and fixed `"chalbe"` -> `"chalu korbe"` (`1143`).
- **`B5_JTR002_BURST_24` (`DMA-JTR-002`)**:
  - `SYN-RPT-1146`: Anchored `"মাছের আড়তের সামনে"` -> `"কদমতলী মাছের আড়তের সামনে"`.
  - `SYN-RPT-1147`: `"komor soman panee uthtase"` -> `"hantu soman panee jome gese"`.
  - `SYN-RPT-1151`: `"pipe fate gese"` -> `"pipe fete gese"`.
- **`B5_GUL014_LOWP_25` (`DMA-GUL-014`)**:
  - `SYN-RPT-1154`: `"চুলার মতো ধিমে পানি"` -> `"চিকন সুতার মতো পানি"`.
  - `SYN-RPT-1156`: `"mdpur community clinic tajmahal rd weak flow 8am"` -> `"mdpur community clinic tajmahal rd 8am theke presar kom"` (Banglish SMS).
  - `SYN-RPT-1158`: Anchored `"ঈদগাহ মাঠ"` -> `"তাজমহল ঈদগাহ মাঠ"`.
  - `SYN-RPT-1159`: Replaced `"Same problem here too!!"` opening.
- **`B5_MDP007_OUTAGE_26` (`DMA-MDP-007`)**:
  - `SYN-RPT-1167`: `"urgent bowser pathan"` -> `"urgent panir gari pathan"`.
- **`B5_DHN003_HEAT_27` (`DMA-DHN-003`)**:
  - `SYN-RPT-1169`: `"আজ বিকাল ৪টায়"` -> `"বিকাল সাড়ে ৩টা থেকে"` (aligned with `09:53:00Z` / 3:53 PM Dhaka timestamp).
  - `SYN-RPT-1172`: `"dhanmndi shankar 36C peak afternoon low pressure"` -> `"dhanmndi shonkor 36C gorome bikal theke presar kom"` (Banglish SMS).
  - `SYN-RPT-1176`: Varied `"Caller reports..."` call-center opening.
- **`B5_MOT012_VIRAL_28` (`DMA-MOT-012`)**: Audited; no edits required.
- **`B5_BRD005_VIRAL_29` (`DMA-BRD-005`)**:
  - `SYN-RPT-1185`: `"তিন দিন ধরে"` -> `"আগামী তিন দিন"`.
  - `SYN-RPT-1188`: Varied English SMS wording vs `SYN-RPT-1180`.
  - `SYN-RPT-1191`: `"bhorai rakhen"` -> `"bhore rakhen"`.
  - `SYN-RPT-1192`: Varied `"Caller asking..."` call-center opening.
- **`B5_MDP019_VIRAL_30` (`DMA-MDP-019`)**:
  - `SYN-RPT-1194`, `1196`, `1199`, `1200`: Diversified Facebook, SMS, WhatsApp forward, and call-center skeletons against `B5_MOT012_VIRAL_28` and `B5_BRD005_VIRAL_29`.
- **Hard Negative Pairs (`HN-097` through `HN-120`)**:
  - `HN-098.text_a`: `"sluice valve flange khule"` -> `"valve er joint khule"`.
  - `HN-104.text_a` & `HN-104.text_b`: `"panee chhitse"` -> `"panee chhitkaitese"`.
  - `HN-110.text_a`: `"chala te"` -> `"chalate"`.
  - `HN-112.text_a`: `"কোনো রাস্তায় লিক নেই"` -> `"রাস্তায় কোনো লিক নেই"`.
  - `HN-113.text_a`: `"october bill batch e ... ashce"` -> `"october er panir bill e ... ashche"`.

## Validation Result

Ran:
```powershell
python "c:\Users\Abdullah Al Mahmud\Desktop\hack\synthetic_data\validate_citizen_batch.py" "c:\Users\Abdullah Al Mahmud\Desktop\hack\synthetic_data\raw\citizen_reports_batch_05.json"
```
Output:
```text
VALIDATION PASSED: batch=dhaka_nrw_synth_batch_05 clusters=30 messages=240 hard_neg=24 gazetteer=20
```

# Manual Quality Review Log — Batch 4 (`citizen_reports_batch_04.json`)

- **Reviewed file**: [citizen_reports_batch_04.json](file:///c:/Users/Abdullah%20Al%20Mahmud/Desktop/hack/synthetic_data/raw/citizen_reports_batch_04.json)
- **Authoritative spec**: [prompt.txt](file:///c:/Users/Abdullah%20Al%20Mahmud/Desktop/hack/prompt.txt) + `Data_Pack` (`dma_master.csv`, `landmark_gazetteer.csv`, `critical_sites.csv`)
- **Coverage audited line-by-line (lines 1–3945 across 6 sequential reads)**:
  - **30 incident clusters** (`B4_UTT011_VALVE_01` through `B4_MOT012_VIRAL_30`)
  - **240 citizen messages** (`SYN-RPT-0721` through `SYN-RPT-0960`)
  - **24 explicit hard negative pairs** (`HN-073` through `HN-096`)
  - **20 gazetteer alias expansions**

## Audit Findings Summary

1. **Authoritative DMA Grounding**: Verified all 30 clusters, 24 hard negatives, and 20 gazetteer entries against the authoritative `Data_Pack` DMA mappings. Zero Gulshan leakage in `DMA-GUL-014` (Mohammadpur Beribadh) and zero Mohammadpur leakage in `DMA-MDP-007` (Mirpur-10 Block A). Fixed a geographic accuracy issue in `DMA-MDP-019` (`SYN-RPT-0894`, `HN-081.text_b`: removed non-existent metro station pillar at the Kalshi Road turning), anchored `SYN-RPT-0940` (`dma_id_hint: "DMA-MDP-019"`) with explicit `pallabi`, anchored `HN-096.text_a` (`dma_a: "DMA-UTT-011"`) with `uttra rajlakshmi`, and anchored landmark-only non-ambiguous messages (`SYN-RPT-0741`, `SYN-RPT-0742`, `SYN-RPT-0758`, `SYN-RPT-0806`) to specific local landmarks.
2. **Guardrails & Privacy**: Confirmed zero PII (no phone numbers, real human names, flat/house numbers, emails, or NIDs), zero punitive/theft accusations, and zero `ground_truth_tag` fields.
3. **Bangla / Banglish Grammar, Naturalness & Prompt-Jargon Removal**:
   - Fixed ungrammatical/garbled Banglish and Bangla: `"panee firtese"` -> `"panee chhitkaitese"` / `"panee chuiye rasta vije jaitese"` (`SYN-RPT-0769`, `SYN-RPT-0882`, `SYN-RPT-0890`, `HN-076`), `"r dhoroner gondho wala ... parse na"` -> `"ar baje gondho wala ... partese na"` (`SYN-RPT-0911`), `"ফাটে গেছে গা"` / `"পাইপ ফাটে"` -> `"ফাইটা গেছে গা"` / `"পাইপ ফাইটা"` (`SYN-RPT-0737`, `SYN-RPT-0869`), `"ফ্লো পাতলা হয়ে গেছে গা"` -> `"পানির ধার একদম সরু হয়ে গেছে গা"` (`SYN-RPT-0939`), `"সব কল শুকনা কাঠ হয়ে গেছে গা"` -> `"সব কল একদম শুকায়া গেছে গা"` (`SYN-RPT-0851`), `"fisfis kore ... curbe jomse"` -> `"chirchir kore ... footpath e jomse"` (`SYN-RPT-0818`, `HN-077`), `"pani bachte bachte"` -> `"hishab kore pani"` (`SYN-RPT-0799`), `"chikón"` -> `"chikon"` (`SYN-RPT-0769`), `"kadha misa"` -> `"kada mesha"` (`SYN-RPT-0903`).
   - Removed prompt/engineering jargon from citizen and operator text: `"acoustic survey দরকার"` (`SYN-RPT-0759`), `"sub-surface leak"` (`SYN-RPT-0807`), `"billing batch"` (`SYN-RPT-0814`), `"possible cross-pipe contamination"` (`SYN-RPT-0910`), `"commercial off-peak reduction"` (`SYN-RPT-0785`), `"tariff invoice spike"` (`SYN-RPT-0736`), `"commercial feeder flushing"` (`SYN-RPT-0794`, `SYN-RPT-0800`), and `"37C afternoon heat demand dip"` (`SYN-RPT-0944`).
   - Fixed time-of-day realism on `SYN-RPT-0922` (at `09:36:00Z` / 3:36 PM Dhaka time, replaced `"office ferot lokjon"` with `"rasta diye hata lokjon"`).
   - Verified all Standard Bangla (`bn`) messages use Bangla numerals where numerals appear.
4. **Cross-Cluster Template De-duplication & Intake Log Variety**:
   - Rewrote verbatim copy-pasted template swaps in the four `same_symptom_diff_dma` pairs (`B4_JTR002_VALVE_14` vs `B4_UTT011_VALVE_13`, `B4_BRD005_LOWP_16` vs `B4_GUL014_LOWP_15`, `B4_GUL014_OUTAGE_18` vs `B4_JTR002_OUTAGE_17`, `B4_BRD005_BURST_20` vs `B4_UTT011_BURST_19`) and diversified `B4_MDP019_VALVE_22` vs `B4_MDP007_VALVE_21` and `B4_MOT012_VIRAL_30` vs `B4_UTT011_VIRAL_29`.
   - Broke up repetitive `; exact <X> missing/unconfirmed/omitted` call-center log templates and `Same problem` / `Same ekhaneo` / `Fwd:` WhatsApp follow-up openings across clusters.
5. **Metadata Consistency**:
   - Fixed `SYN-RPT-0880` (`call_center` intake log had erroneous `is_viral_repost: true` -> `false`).
   - Fixed `true_lang: "banglish"` mismatches on SMS fragments: converted `SYN-RPT-0723`, `SYN-RPT-0733`, `SYN-RPT-0771`, `SYN-RPT-0780`, `SYN-RPT-0797`, `SYN-RPT-0819`, `SYN-RPT-0837`, `SYN-RPT-0867`, `SYN-RPT-0899`, `SYN-RPT-0907`, `SYN-RPT-0956` to genuine Banglish shorthand, and updated `SYN-RPT-0738`, `SYN-RPT-0827`, `SYN-RPT-0875`, `SYN-RPT-0891` to `true_lang: "en"` to match their English shorthand texts.
   - Confirmed every cluster preserves ~3 `dma_id_hint` present / ~3 landmark-only (`dma_id_hint: null, is_location_ambiguous: false`) / ~2 ambiguous (`dma_id_hint: null, is_location_ambiguous: true`) and 1–2 valid intra-cluster `explicit_duplicate_of` links.

## Modified Items Log (106 Messages across 28 Clusters + 4 Hard Negative Pairs)

- **`B4_UTT011_VALVE_01` (`DMA-UTT-011`)**:
  - `SYN-RPT-0723`: `"uttra sec 7 house building valve joint leak footpath"` -> `"uttra sec 7 house building footpath er valve joint diye pani porse"` (SMS matches `true_lang: "banglish"`).
- **`B4_UTT011_BILL_02` (`DMA-UTT-011`)**:
  - `SYN-RPT-0733`: `"uttra sec7 house bldg bill jump 3x pls check meter"` -> `"uttra sec7 house bldg panir bill 3x beshi asche pls check"` (genuine Banglish SMS).
  - `SYN-RPT-0735`: Rewrote `"Same problem..."` opening and fixed `"masshe"` -> `"mashe"`.
  - `SYN-RPT-0736`: Removed `"tariff invoice spike"` jargon and varied call-center intake wording.
- **`B4_JTR002_BURST_03` (`DMA-JTR-002`)**:
  - `SYN-RPT-0737`: `"ফাটে গেছে গা"` -> `"ফাইটা গেছে গা"` (colloquial Dhaka Bangla grammar).
  - `SYN-RPT-0738`: `true_lang: "banglish"` -> `"en"` (English SMS fragment).
  - `SYN-RPT-0741`: `"হাসপাতাল গেটের ডানে"` -> `"দোলাইপাড় হাসপাতাল গেটের ডানে"` (grounded non-ambiguous landmark).
  - `SYN-RPT-0742`: Anchored `"the community general hospital access lane"` -> `"the Dholaipar-Kadamtali general hospital access lane"` and `"patient vehicles"` -> `"ambulances and commuters"`.
  - `SYN-RPT-0744`: Varied call-center opening and removed `; street name unclear` suffix.
- **`B4_JTR002_MAINT_04` (`DMA-JTR-002`)**: Audited; no edits required.
- **`B4_BRD005_UGLEAK_05` (`DMA-BRD-005`)**:
  - `SYN-RPT-0755`: `"রাতেও ফোঁটা ফোঁটা স্বচ্ছ পানি জমে থাকে"` -> `"রাতের বেলা সবসময় পরিষ্কার পানি চুঁইয়ে জমে থাকে"`.
  - `SYN-RPT-0756`: `"shii shii"` -> `"sii sii"`.
  - `SYN-RPT-0758`: Anchored `"the closed hardware market stalls"` -> `"the Ray Shaheb Bazar hardware market stalls"`.
  - `SYN-RPT-0759`: Removed `"acoustic survey দরকার"` jargon -> `"WASA টিম এসে পরীক্ষা করা দরকার"`.
  - `SYN-RPT-0760`: Varied `"Fwd:"` opening and `"fate gese"` -> `"futo hoise"`.
- **`B4_BRD005_QUAL_06` (`DMA-BRD-005`)**:
  - `SYN-RPT-0765`: `"মুখ ধোয়াও যাইতেছে না"` -> `"হাত-মুখও ধোয়া যাইতেছে না"`.
  - `SYN-RPT-0767`: Varied `"Same ekhaneo..."` -> `"Bhai ekhaneo ekdom nongra pani ashche..."`.
  - `SYN-RPT-0768`: Varied call-center intake log structure.
- **`B4_GUL014_VALVE_07` (`DMA-GUL-014`)**:
  - `SYN-RPT-0769`: `"chikón dharay panee firtese"` -> `"chikon dharay panee chhitkaitese"`.
  - `SYN-RPT-0771`: `"beribandh primary school gate valve joint leak since 730am"` -> `"beribandh school gate valve joint diye panee porse 730am"` (genuine Banglish SMS).
  - `SYN-RPT-0772`: `"পা পিছলা হয়ে গেছে"` -> `"রাস্তা পিছলা হয়ে গেছে"`.
  - `SYN-RPT-0775`: `"কল-মুখের লিকটা"` -> `"ভালভের জয়েন্টের লিকটা"`.
  - `SYN-RPT-0776`: Varied call-center intake log structure.
- **`B4_GUL014_BILL_08` (`DMA-GUL-014`)**:
  - `SYN-RPT-0780`: `"mdpur beribad school road double water bill mismatch"` -> `"mdpur beribad school rd panir bill 2x beshi asche"` (genuine Banglish SMS).
  - `SYN-RPT-0783`: Varied `"Same issue..."` opening.
  - `SYN-RPT-0784`: Varied call-center intake log structure.
- **`B4_MOT012_LOWP_09` (`DMA-MOT-012`)**:
  - `SYN-RPT-0785`: Replaced `"Friday commercial off-peak reduction"` with `"Since offices reopened Sunday morning after the Friday weekend..."`.
  - `SYN-RPT-0792`: `"sucking air; block number unclear"` -> `"causing booster pumps to draw air in the office block."`.
- **`B4_MOT012_MAINT_10` (`DMA-MOT-012`)**:
  - `SYN-RPT-0794`: `"Friday-weekend commercial feeder flushing"` -> `"scheduled weekend line flushing"`.
  - `SYN-RPT-0797`: `"motejheel dilkusha scheduled line wash finish time?"` -> `"motejheel dilkusha line wash kaj kokhon sesh hobe?"` (genuine Banglish SMS).
  - `SYN-RPT-0799`: `"pani bachte bachte use koren"` -> `"sobai hishab kore pani use koren"`.
  - `SYN-RPT-0800`: Removed `"commercial feeder flushing"` phrasing and varied call-center wording.
- **`B4_DHN003_UGLEAK_11` (`DMA-DHN-003`)**:
  - `SYN-RPT-0806`: Anchored `"the medical diagnostic center"` -> `"the Dhanmondi Diagnostic Center off Satmasjid Road"`.
  - `SYN-RPT-0807`: Removed `"sub-surface leak"` jargon and fixed `"গড়ায়"` -> `"গড়িয়ে"`.
  - `SYN-RPT-0808`: Varied `"Same ekhaneo..."` opening.
- **`B4_DHN003_BILL_12` (`DMA-DHN-003`)**:
  - `SYN-RPT-0814`: Removed `"WASA billing batch"` jargon -> `"WASA bill এ ভুল করে double charge এসেছে!"`.
  - `SYN-RPT-0815`: `"basar kagojeo"` -> `"basar bill er kagojeo"`.
  - `SYN-RPT-0816`: Varied call-center intake log structure.
- **`B4_UTT011_VALVE_13` (`DMA-UTT-011`)**:
  - `SYN-RPT-0818`: `"fisfis kore ... curbe jomse"` -> `"chirchir kore ... footpath e jomse"`.
  - `SYN-RPT-0819`: `"uttra azampur t-junction valve pit spraying since 530am"` -> `"uttra azampur t-junction valve pit pani ber hosse 530am"`.
  - `SYN-RPT-0821`: `"রাস্তা ভাসতেসে"` -> `"রাস্তা ভেসে যাইতেসে"`.
  - `SYN-RPT-0824`: Varied call-center intake log structure.
- **`B4_JTR002_VALVE_14` (`DMA-JTR-002`) — De-duplicated vs `B4_UTT011_VALVE_13`**:
  - `SYN-RPT-0825`, `SYN-RPT-0826`, `SYN-RPT-0828`, `SYN-RPT-0829`, `SYN-RPT-0830`, `SYN-RPT-0831`, `SYN-RPT-0832`: Rewrote verbatim copy-pasted skeletons across Standard Bangla, Banglish, English, colloquial Bangla, mixed social post, WhatsApp forward, and call-center log while keeping 5:30 AM Shanir Akhra / Jatrabari valve-pit context.
  - `SYN-RPT-0827`: Varied SMS wording and fixed `true_lang: "banglish"` -> `"en"`.
- **`B4_GUL014_LOWP_15` (`DMA-GUL-014`)**:
  - `SYN-RPT-0837`: `"mdpur town hall weak pressure since 6pm clinic tank low"` -> `"mdpur town hall 6pm theke presar kom clinic tank khali"`.
  - `SYN-RPT-0840`: Varied call-center intake log structure.
- **`B4_BRD005_LOWP_16` (`DMA-BRD-005`) — De-duplicated vs `B4_GUL014_LOWP_15`**:
  - `SYN-RPT-0841` through `SYN-RPT-0848`: Rewrote all 8 messages to remove verbatim sentence templates copied from `B4_GUL014_LOWP_15` while preserving 6 PM low-pressure / upper-floor symptom cues around Johnson Road and Bahadur Shah Park / Victoria Park.
- **`B4_JTR002_OUTAGE_17` (`DMA-JTR-002`)**:
  - `SYN-RPT-0851`: `"সব কল শুকনা কাঠ হয়ে গেছে গা"` -> `"সব কল একদম শুকায়া গেছে গা"`.
  - `SYN-RPT-0856`: Varied call-center intake log structure.
- **`B4_GUL014_OUTAGE_18` (`DMA-GUL-014`) — De-duplicated vs `B4_JTR002_OUTAGE_17`**:
  - `SYN-RPT-0857` through `SYN-RPT-0864`: Rewrote all 8 messages to remove verbatim templates copied from `B4_JTR002_OUTAGE_17`, fixed `"gari niye pani ana lagtese"` -> `"jar er pani kine kine chola lagtese bhai!"`, and preserved 18-hour outage framing around Adabor / Noorjahan Road / Mohammadpur Community Clinic.
- **`B4_UTT011_BURST_19` (`DMA-UTT-011`)**:
  - `SYN-RPT-0867`: `"uttra sec7 jashimuddin rd 6in pipe burst waist high"` -> `"uttra sec7 jashimuddin rd 6in pipe fete panee uthtese"`.
  - `SYN-RPT-0869`: `"পাইপ ফাটে"` -> `"পাইপ ফাইটা"`.
  - `SYN-RPT-0872`: Varied call-center intake log structure.
- **`B4_BRD005_BURST_20` (`DMA-BRD-005`) — De-duplicated vs `B4_UTT011_BURST_19`**:
  - `SYN-RPT-0873`, `SYN-RPT-0874`, `SYN-RPT-0876`, `SYN-RPT-0877`, `SYN-RPT-0878`, `SYN-RPT-0880`: Rewrote burst descriptions to remove copied skeletons from `B4_UTT011_BURST_19` and fit Old Dhaka Sadarghat/Nawabpur street context (including `"hantu porjonto panee jome gese"` in `0874` and fixing `is_viral_repost: false` on `0880`).
  - `SYN-RPT-0875`: Varied SMS wording and fixed `true_lang: "banglish"` -> `"en"`.
- **`B4_MDP007_VALVE_21` (`DMA-MDP-007`)**:
  - `SYN-RPT-0882`: `"panee firtese"` -> `"panee chhitkaitese"`.
  - `SYN-RPT-0888`: Varied call-center intake log structure.
- **`B4_MDP019_VALVE_22` (`DMA-MDP-019`)**:
  - `SYN-RPT-0890`: `"panee firtese"` -> `"panee chuiye rasta vije jaitese"`.
  - `SYN-RPT-0891`: `true_lang: "banglish"` -> `"en"` (English SMS fragment).
  - `SYN-RPT-0892`: De-templated English opening from `SYN-RPT-0884`.
  - `SYN-RPT-0894`: Removed inaccurate metro pillar claim at Kalshi Road turning (`"Mirpur 11 Block B থেকে Kalshi Road যাওয়ার মোড়ের junction valve টা..."`).
  - `SYN-RPT-0895`: `"valve diye pani fete ber hosse"` -> `"valve er joint diye pani chhitke ber hosse"`.
  - `SYN-RPT-0896`: Varied call-center intake log structure.
- **`B4_GUL014_QUAL_23` (`DMA-GUL-014`)**:
  - `SYN-RPT-0899`: `"mdpur beribadh bosila sandy muddy tap water 8am"` -> `"mdpur beribadh bosila balu ar kada pani 8am"`.
  - `SYN-RPT-0903`: `"balu r kadha misa"` -> `"balu ar kada mesha"`.
  - `SYN-RPT-0904`: Varied call-center intake log structure.
- **`B4_DHN003_QUAL_24` (`DMA-DHN-003`)**:
  - `SYN-RPT-0907`: `"dhanmndi 27 shankar dirty smelly water since 830am"` -> `"dhanmndi 27 shankar ghola gondho pani since 830am"`.
  - `SYN-RPT-0910`: `"possible cross-pipe contamination!"` -> `"মনে হয় ড্রেনের লাইন মিশে গেছে!"`.
  - `SYN-RPT-0911`: `"ghola r dhoroner gondho wala panee asche, keu use korte parse na!"` -> `"ghola ar baje gondho wala panee ashche, keu use korte partese na!"`.
  - `SYN-RPT-0912`: Varied call-center intake log structure.
- **`B4_BRD005_OUTAGE_25` (`DMA-BRD-005`)**:
  - `SYN-RPT-0916`: `"Residential tenements"` -> `"Old residential apartments"`.
  - `SYN-RPT-0920`: Varied call-center intake log structure.
- **`B4_MOT012_BURST_26` (`DMA-MOT-012`)**:
  - `SYN-RPT-0921`: `"প্রবল জলাবদ্ধতা"` -> `"তীব্র জলাবদ্ধতা"`.
  - `SYN-RPT-0922`: `"fate panee chotkaitase, motijil office ferot lokjon"` -> `"faita panee chhitkaitase, rasta diye hata lokjon"` (matches 3:36 PM Dhaka timestamp).
  - `SYN-RPT-0928`: Varied call-center intake log structure.
- **`B4_MDP007_HEAT_27` (`DMA-MDP-007`)**:
  - `SYN-RPT-0934`: `"সকালেও ঠিক ছিল"` -> `"সকালে ঠিক ছিল"`.
- **`B4_MDP019_HEAT_28` (`DMA-MDP-019`)**:
  - `SYN-RPT-0937`: `"চাহিদা বেড়ে যাওয়ায় চাপ পড়েছে"` -> `"চাহিদা বেড়ে যাওয়ায় সরবরাহে চাপ কমে গেছে"`.
  - `SYN-RPT-0939`: `"গোসল-ট্যাংকি ভরার চাপ, তাই লাইনে ফ্লো পাতলা হয়ে গেছে গা"` -> `"একসাথে মোটর ছাড়ায় লাইনে পানির ধার একদম সরু হয়ে গেছে গা"`.
  - `SYN-RPT-0940`: Added explicit `pallabi` prefix (`"pallabi mirpur 11 block b te..."`) to anchor `dma_id_hint: "DMA-MDP-019"`.
  - `SYN-RPT-0944`: Removed `"37C afternoon heat demand dip"` jargon -> `"weak afternoon pressure during 37C heatwave"`.
- **`B4_UTT011_VIRAL_29` (`DMA-UTT-011`)**: Audited; no edits required.
- **`B4_MOT012_VIRAL_30` (`DMA-MOT-012`)**:
  - `SYN-RPT-0956`: `"kamalapur shapla chattar friday total cutoff rumor real?"` (`"en"`) -> `"kamalapur shapla chattar friday pani off rumour sotti naki?"` (`"banglish"`), diversifying vs `SYN-RPT-0948`.
  - `SYN-RPT-0957`: Rephrased English portal report to avoid matching `SYN-RPT-0949` sentence opening.
- **Hard Negative Pairs (`HN-073` through `HN-096`)**:
  - `HN-076.text_a`: `"panee firtese rasta kachha hoye gese"` -> `"panee chhitkaitese rasta vije kada hoye gese"`.
  - `HN-077.text_a` & `HN-077.text_b`: `"fisfis kore panee ber hoye curbe jomse"` -> `"chirchir kore panee ber hoye footpath e jomse"`.
  - `HN-081.text_b`: `"kalshi road turning e metro stn niche"` -> `"kalshi road turning er dike"` (accurate Mirpur-12/Kalshi geography).
  - `HN-096.text_a`: Grounded `DMA-UTT-011` in standalone text (`"shohore 72 ghonta"` -> `"uttra rajlakshmi dike naki 72 ghonta"`).

## Validation Result

Ran:
```powershell
python "c:\Users\Abdullah Al Mahmud\Desktop\hack\synthetic_data\validate_citizen_batch.py" "c:\Users\Abdullah Al Mahmud\Desktop\hack\synthetic_data\raw\citizen_reports_batch_04.json"
```
Output:
```text
VALIDATION PASSED: batch=dhaka_nrw_synth_batch_04 clusters=30 messages=240 hard_neg=24 gazetteer=20
```

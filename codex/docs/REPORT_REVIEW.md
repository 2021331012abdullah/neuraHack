# Blind Bangla / Banglish report review

Reviewer ID: BN-LINGUIST-01

Read each pair as two synthetic reports received within the same DMA and time window. Decide whether the second message repeats the same submission, reports a separate observation of a possibly shared incident, or concerns something else. Read both languages. You may mark uncertainty when the wording cannot establish identity.

Choose one word on every Decision line.

- **repost** means the wording supports a retelling, translation or forwarding of the same submission.
- **independent** means the text supports a separate witness or independently observed symptom at a possibly shared incident.
- **different** means the reports concern distinct issues or events.
- **uncertain** means the evidence is insufficient to distinguish these possibilities.

Complete the worksheet before viewing matcher results. Use a synthetic reviewer ID. Add a short reason if a case is borderline. Save your copy as UTF-8 Markdown. With the desk running, execute `python tests/score_review.py path/to/completed.md` from the project folder. Add `--port 8774` if using the local preview. The evaluator compares both matchers at the frozen thresholds, records your labels locally and excludes uncertain labels from precision and recall. Counts cover only the twelve designated pairs.

### P01

DMA DMA-MDP-007

A. মিরপুর দশের নীল ফটকে সাড়ে আটটায় কল শুকনো ছিল।

B. Forwarding the blue-gate message: dry tap at half past eight, Mirpur ten.

Decision: repost

Reason (optional): B explicitly states it is forwarding A's message and translates the exact time, landmark ("নীল ফটক" / "blue-gate"), location, and dry-tap symptom.

### P02

DMA DMA-DHN-003

A. আমি সাতাশের ক্লিনিকে নিজের কল থেকে এক বালতি ভরতে কুড়ি মিনিট গুনেছি।

B. Ami 27 er bakery te kaj kori, nijer sink e jol aste onek deri; clinic er kotha jani na.

Decision: independent

Reason (optional): Separate first-person witnesses at different Road 27 premises (clinic vs. bakery) independently observe slow water flow, and B explicitly disclaims knowledge of the clinic.

### P03

DMA DMA-GUL-014

A. বেড়িবাঁধের পুরোনো রাস্তায় বৃষ্টির পানি জমেছে, কল ঠিক আছে।

B. Beribadh purono road e bashar tap e jol nai, rastay brishtir pani dekhi nai.

Decision: different

Reason (optional): Directly contradictory conditions and distinct issues: A reports street rainwater accumulation with working taps ("কল ঠিক আছে"), whereas B reports a dry home tap and no rainwater on the road.

### P04

DMA DMA-MDP-007

A. মিরপুর দশ, টিকিট ঘরের পানির কল থেকে কাদা আসছে।

B. Quoting my ticket booth complaint from Mirpur 10: muddy tap water.

Decision: repost

Reason (optional): B explicitly states it is quoting its own earlier Mirpur 10 ticket-booth complaint ("টিকিট ঘর") with the exact muddy-tap-water report.

### P05

DMA DMA-DHN-003

A. শংকরে সাদা গেটের পাইপে শোঁ শোঁ শব্দ শুনলাম।

B. Shankar sada gate e shobdo shunsi, kothay theke bolte parbo na.

Decision: uncertain

Reason (optional): B hears an unspecified sound at Shankar white gate and cannot identify its source ("kothay theke bolte parbo na"), leaving insufficient wording to distinguish A's pipe hiss from an unrelated ambient noise.

### P06

DMA DMA-GUL-014

A. আমি বেড়িবাঁধের চায়ের দোকানের কল দেখেছি, চাপ অল্প।

B. I checked the school kitchen myself at Beribadh; the water is barely flowing there too.

Decision: independent

Reason (optional): Separate first-person witnesses at distinct places in Beribadh (tea stall vs. school kitchen) independently observe low water pressure/flow ("there too").

### P07

DMA DMA-MDP-007

A. কাজীপাড়ার বাসায় পানি ঠিক আছে কিন্তু বিল দ্বিগুণ।

B. Kazipara: amar ghore bill thik ache, kintu pipe theke pani ber hoy na.

Decision: different

Reason (optional): Distinct and contradictory issues in Kazipara: A reports working water with a doubled bill, while B reports a normal bill with no water coming from the pipe.

### P08

DMA DMA-DHN-003

A. সাতাশ নম্বর সড়ক, লাল শাটারের পাশের মিটারের ঢাকনা দুলছে।

B. Reposting the red shutter meter-cover message from Road 27; same location and observation.

Decision: repost

Reason (optional): B explicitly states it is reposting A's Road 27 red-shutter loose meter-cover submission with the same location and observation.

### P09

DMA DMA-GUL-014

A. বসিলায় ফুটপাথ ভেজা। পাইপ কি না জানি না।

B. Bosila footpath veja, karon keu janen?

Decision: uncertain

Reason (optional): Both note a wet footpath in Bosila without confirming a water pipe ("পাইপ কি না জানি না" / "karon keu janen?") or distinguishing a bilingual re-post from a separate passerby or non-pipe water.

### P10

DMA DMA-MDP-007

A. দশ নম্বর বাজারের পূর্ব পাশ, কল থেকে লালচে পানি।

B. East side of market ten: sending the same reddish-water complaint again as requested.

Decision: repost

Reason (optional): B explicitly states it is resending the same reddish-water complaint from the east side of Market 10 ("দশ নম্বর বাজারের পূর্ব পাশ").

### P11

DMA DMA-DHN-003

A. সকালে স্কুলের দারোয়ান হিসেবে ট্যাংক খালি পেলাম।

B. Ami pasher pharmacy te achhi. Amader alada tank o dupure khali dekhlam.

Decision: independent

Reason (optional): Separate witnesses at adjacent premises (school guard in the morning vs. next-door pharmacy worker at noon) independently report their separate water tanks empty.

### P12

DMA DMA-GUL-014

A. বাঁধের মোড়ে মিটার ঘুরছে অথচ দোকান বন্ধ।

B. Badh er morer dokan bondho, shamner hydrant e pani chuiye porchhe.

Decision: independent

Reason (optional): Two distinct, non-contradictory leak symptoms observed at the same closed shop at Badh-er mor (meter spinning despite closed shop vs. water seeping at the hydrant in front), consistent with a possibly shared leak incident.


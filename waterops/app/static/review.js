// Read-only tools always use the snapshot that was visible when the operator opened them.
const reviewDialog = document.querySelector('#review-dialog');
const reviewBody = reviewDialog.querySelector('.review-body');
const reviewTitle = reviewDialog.querySelector('h2');
let reviewSequence = 0;

function showReview(title) {
  reviewTitle.textContent = title;
  reviewBody.textContent = 'Loading…';
  if (!reviewDialog.open) reviewDialog.showModal();
  return ++reviewSequence;
}
reviewDialog.addEventListener('close', () => { reviewSequence++; });
reviewDialog.querySelector('button').onclick = () => reviewDialog.close();

function refDetails(ref) {
  return '<details class="evidence-reference"><summary>' + safe(ref.kind + ' · ' + ref.id) +
    '</summary><dl>' + Object.entries(ref.fields).map(([k,v]) => '<dt>' + safe(k) + '</dt><dd>' +
    safe(referenceValue(k,v)) + '</dd>').join('') + '</dl></details>';
}
function renderHandoff(h) {
  return '<p class="small muted">' + safe([h.dma,h.case_id,h.snapshot_id,h.as_of].join(' · ')) +
    '</p><p>Owner / দায়িত্বে · ' + safe(h.owner || 'Unassigned / অনির্ধারিত') + ' · ' + safe(h.status) +
    (h.review_required ? ' · <span class="pill warn">Human review required</span>' : '') +
    '</p><div class="handoff-languages">' + ['en','bn'].map(lang => '<section lang="' + lang +
    '"><h3>' + safe(h['heading_'+lang]) + '</h3><p><strong>' + safe(h['next_'+lang]) +
    '</strong></p>' + h.lines.map(line => '<p>' + safe(line[lang]) + ' ' + line.refs.map(i =>
    '<a href="#handoff-ref-' + i + '" data-open-ref="' + i + '">[' + (i+1) + ']</a>').join(' ') +
    '</p>').join('') + '</section>').join('') + '</div><h3>Evidence at handoff</h3>' +
    h.references.map((ref,i) => '<div id="handoff-ref-'+i+'">'+refDetails(ref)+'</div>').join('') +
    '<p class="small muted">Presentation · ' + safe(h.generation.model ? 'Gemini validated layout · ' + h.generation.model : 'Local template (LLM not used)') + '</p>';
}
function renderAssignCrewModal(actionId) {
  const row = snapshot.entries.find(e => e.id === actionId);
  if (!row) return '<p class="small muted">Select a queued DMA action first.</p>';
  const roster = snapshot.crew_capacity || [];
  const held = row.action === 'acoustic' && (row.review_required || row.case?.work_block);
  const alreadyAssigned = row.case && row.case.status !== 'open' && row.case.status !== 'escalated';
  const currentDemo = !held && !historical ? demoCrewTags[row.id] : '';
  const banner = held ?
    '<p class="hold-note">' + safe(row.case?.work_block || 'Telemetry verification required before acoustic dispatch.') + '</p>' :
    (historical ? '<p class="small muted">Historical frame is read-only. Return to live shift to assign crews.</p>' :
      (alreadyAssigned ? '<p class="small muted">Case is <strong>' + safe(row.case.status) + '</strong> · Owner ' + safe(row.case.owner) +
        (row.case.crew_id ? ' · Assigned crew <code>' + safe(row.case.crew_id) + '</code>' : '') + '.</p>' :
        (currentDemo ? '<div class="replay-result" style="margin-bottom:8px"><span>UI demo preview active: <strong>' +
          safe(currentDemo) + '</strong></span><button type="button" class="btn quiet" data-demo-assign-id="' + safe(row.id) +
          '" data-demo-assign-crew="">Clear demo tag</button></div>' : '')));

  const cards = roster.map(crew => {
    const isRealEligible = !historical && !held && !alreadyAssigned && row.eligible_crews.includes(crew.crew_id);
    const canDemo = !historical && !held && !alreadyAssigned && !isRealEligible;
    const isThisDemo = currentDemo === crew.crew_id;
    let actionBtn = '<span class="pill neutral">Unavailable</span>';
    if (isRealEligible) {
      actionBtn = '<button type="button" class="btn primary" data-quick-assign-id="' + safe(row.id) +
        '" data-quick-assign-crew="' + safe(crew.crew_id) + '">Assign crew</button>';
    } else if (held) {
      actionBtn = '<span class="pill warn">Held</span>';
    } else if (row.case?.crew_id === crew.crew_id) {
      actionBtn = '<span class="pill cyan">Assigned</span>';
    } else if (canDemo) {
      actionBtn = '<button type="button" class="btn ' + (isThisDemo ? 'primary' : 'quiet') + '" data-demo-assign-id="' + safe(row.id) +
        '" data-demo-assign-crew="' + safe(isThisDemo ? '' : crew.crew_id) + '">' + (isThisDemo ? 'Demo assigned' : 'Demo assign') + '</button>';
    }
    return '<div class="crew-card"><div class="crew-card-head"><strong>' + safe(crew.crew_name) + '</strong>' +
      actionBtn + '</div><p class="small muted" style="margin-top:4px">' + safe(crew.crew_id + ' · ' + crew.jobs_used + '/' + crew.capacity + ' jobs · ' +
      crew.availability.replaceAll('_', ' ')) + '</p></div>';
  }).join('');

  return '<p class="small"><strong>' + safe(row.name) + ' · ' + safe(row.title) + '</strong> <span class="mono muted">(' +
    safe(row.dma_id) + ')</span></p>' + banner + '<div class="crew-popup-grid">' + cards + '</div>';
}

reviewDialog.addEventListener('click', e => {
  if (e.target === reviewDialog) { reviewDialog.close(); return; }
  const quickBtn = e.target.closest('[data-quick-assign-id]');
  if (quickBtn) {
    const id = quickBtn.dataset.quickAssignId;
    const crewId = quickBtn.dataset.quickAssignCrew;
    delete demoCrewTags[id];
    reviewDialog.close();
    update('/api/cases/' + encodeURIComponent(id) + '/transitions', {
      action: 'assign',
      actor: 'Shift coordinator',
      reason: 'Assigned ' + crewId + ' from shift cockpit',
      crew_id: crewId,
      request_id: crypto.randomUUID(),
      snapshot_id: snapshot.snapshot_id
    });
    return;
  }
  const demoBtn = e.target.closest('[data-demo-assign-id]');
  if (demoBtn) {
    const id = demoBtn.dataset.demoAssignId;
    const crewId = demoBtn.dataset.demoAssignCrew;
    if (crewId) demoCrewTags[id] = crewId;
    else delete demoCrewTags[id];
    reviewBody.innerHTML = renderAssignCrewModal(id);
    if (view === 'queue') renderQueue();
    return;
  }
  const selectBtn = e.target.closest('[data-modal-dma]');
  if (selectBtn) {
    const dmaId = selectBtn.dataset.modalDma;
    const matchedAction = snapshot.entries.find(row => row.dma_id === dmaId);
    selected = matchedAction ? matchedAction.id : 'area:' + dmaId;
    if (view !== 'queue') { view = 'queue'; render(); }
    else { renderQueue(); }
    reviewDialog.close();
    document.querySelector('#evidence')?.focus({ preventScroll: true });
    return;
  }
  const link = e.target.closest('[data-open-ref]');
  if (!link) return;
  const idx = Number(link.dataset.openRef);
  const details = Number.isInteger(idx) ? reviewDialog.querySelector('#handoff-ref-' + idx + ' details') : null;
  if (details) details.open = true;
});

function renderAllDmasModal() {
  const activeDma = snapshot.entries.find(r => r.id === selected)?.dma_id || (selected?.startsWith('area:') ? selected.slice(5) : null);
  const cards = snapshot.areas.map(area => {
    const t = area.temporal;
    const isSel = activeDma === area.dma_id;
    const topAction = snapshot.entries.find(e => e.dma_id === area.dma_id);
    return '<button type="button" class="dma-popup-card' + (isSel ? ' selected' : '') + '" data-modal-dma="' + safe(area.dma_id) + '">' +
      '<div class="dma-popup-head"><div><strong>' + safe(area.name) + '</strong><small class="mono muted" style="display:block">' +
      safe(area.dma_id) + '</small></div>' + pressurePill(area.pressure.status) + '</div>' +
      '<div class="dma-popup-metrics"><span>Gap ' + number(t.gap) + ' kL/d</span><span>Night ' +
      number(t.latest?.night_flow_kl_h) + ' kL/h</span><span>Reports ' + area.reports.raw + '</span></div>' +
      '<small class="' + (topAction ? 'accent-text' : 'muted') + '">' +
      safe(topAction ? 'Rank #' + topAction.rank + ' · ' + topAction.title + ' (' + number(topAction.score, 1) + ')' : 'No queued alert · view record') +
      '</small></button>';
  }).join('');
  return '<p class="small muted">Select any DMA record to open its full evidence drawer cleanly.</p>' +
    '<div class="dma-popup-grid">' + cards + '</div>';
}

function renderCrewCapacityModal() {
  const roster = snapshot.crew_capacity || [];
  const availability = {available:'Available', off_shift:'Off shift', roster_busy:'Rostered busy',
    assigned:'Assigned', capacity_reached:'Capacity reached'};
  const skillNames = {acoustic_survey:'Acoustic survey', excavation_repair:'Excavation and repair',
    pressure_survey:'Pressure survey', meter_audit:'Meter audit'};
  if (!roster.length) return '<p class="small muted">Roster capacity is unavailable in this snapshot.</p>';
  const used = roster.reduce((s, c) => s + (c.jobs_used || 0), 0);
  const total = roster.reduce((s, c) => s + (c.capacity || 0), 0);
  const cards = roster.map(crew => '<div class="crew-card"><div class="crew-card-head"><strong>' + safe(crew.crew_name) + '</strong>' +
    pill(availability[crew.availability] || crew.availability, crew.availability === 'available' ? '' : 'neutral') +
    '</div><p class="small muted" style="margin-top:4px">' + safe(crew.crew_id + ' · ' + (skillNames[crew.crew_type] || crew.crew_type)) +
    '</p><div class="crew-load"><span>' + crew.jobs_used + '/' + crew.capacity + ' jobs booked</span><meter min="0" max="' +
    crew.capacity + '" value="' + crew.jobs_used + '" aria-label="Shift jobs booked for ' + safe(crew.crew_name) + '">' +
    crew.jobs_used + ' of ' + crew.capacity + '</meter></div>' +
    '<small class="muted" style="display:block;margin-top:5px">' + safe(utc(crew.shift_start) + ' to ' + utc(crew.shift_end)) + '</small>' +
    (crew.active_case_id ? '<small class="active-crew-case">Active case <code>' + safe(crew.active_case_id) + '</code></small>' : '') +
    '</div>').join('');
  return '<p class="small muted">Replay clock · ' + safe(utc(snapshot.as_of)) + ' · Total shift bookings ' + used + '/' + total + '</p>' +
    '<div class="crew-popup-grid">' + cards + '</div>';
}
function compareFields(before, after) {
  const names = {rank:'Queue rank',score:'Priority score',confidence:'Confidence',review_required:'Review required',
    pressure:'Pressure feed',last_live:'Last live UTC',observed_at:'Meter observation UTC',quality_effective_at:'Quality flag effective UTC',
    night_flow_kl_h:'Night flow (kL/h)',balance_gap_kl_d:'Balance gap (kL/day)',report_groups:'Report groups',
    eligible_crews:'Eligible crews',contributions:'Weighted factors',next_step:'Next action',fallback:'Fallback ranker'};
  function fmt(v) {
    if (v == null) return '—';
    if (typeof v === 'number') return String(Math.round(v*100)/100);
    if (Array.isArray(v)) return v.join(', ') || 'None';
    if (typeof v === 'object') return Object.entries(v).map(([k,x]) => k+' '+fmt(x)).join(' · ') || 'None';
    return String(v);
  }
  return Object.entries(names).filter(([k]) => JSON.stringify(before?.[k]) !== JSON.stringify(after?.[k]))
    .map(([k,n]) => '<tr><th>'+safe(n)+'</th><td>'+safe(fmt(before?.[k]))+'</td><td>'+safe(fmt(after?.[k]))+'</td></tr>').join('');
}
async function comparisonPanel(target, seq) {
  const ids = await request('/api/snapshots');
  if(seq !== reviewSequence) return;
  const others = ids.filter(r=>r.snapshot_id!==target);
  if (!others.length) { reviewBody.textContent='Replay a scenario or record a decision to create a second snapshot.'; return; }
  reviewBody.innerHTML = '<label>Compare with <select id="compare-base">'+others.map(r=>'<option value="'+safe(r.snapshot_id)+'">'+
    safe(r.snapshot_id+' · '+utc(r.published_at))+'</option>').join('')+'</select></label><p>Selected snapshot · '+safe(target)+'</p><div id="compare-result"></div>';
  const select=reviewBody.querySelector('select');
  const updateDiff=async()=>{
    const from=select.value, out=reviewBody.querySelector('#compare-result');
    try {
      const d=await request('/api/comparison?'+new URLSearchParams({before:from,after:target}));
      if (seq!==reviewSequence || select.value!==from) return;
      out.innerHTML=d.changes.map(r=>'<section class="section"><h3>'+safe(r.name+' · '+r.title)+'</h3><table><thead><tr><th>Evidence</th><th>Comparison snapshot</th><th>Selected</th></tr></thead><tbody>'+
        compareFields(r.before,r.after)+'</tbody></table></section>').join('') || '<p>These decisions and their evidence are identical.</p>';
    } catch(e){ if (seq===reviewSequence) out.textContent=e.message; }
  };
  select.onchange=updateDiff; await updateDiff();
}
document.addEventListener('click',async event=>{
  const b=event.target.closest('[data-review-tool]');
  if(!b || !snapshot) return;
  const tool=b.dataset.reviewTool, target=snapshot.snapshot_id;
  const seq=showReview({assign:'Assign field crew',dmas:'All eight DMA records',crews:'Crew capacity & shift roster',handoff:'Bilingual shift handoff',compare:'What changed?',roles:'Role ablation',benchmark:'Scenario B · masked-link benchmark'}[tool]);
  try {
    if(tool==='assign'){ reviewBody.innerHTML=renderAssignCrewModal(b.dataset.key); return; }
    if(tool==='dmas'){ reviewBody.innerHTML=renderAllDmasModal(); return; }
    if(tool==='crews'){ reviewBody.innerHTML=renderCrewCapacityModal(); return; }
    if(tool==='compare'){ await comparisonPanel(target,seq); return; }
    if(tool==='handoff'){
      const h=await request('/api/handoff/'+encodeURIComponent(b.dataset.key)+'?snapshot_id='+encodeURIComponent(target),{});
      if(seq===reviewSequence) reviewBody.innerHTML=renderHandoff(h);
      return;
    }
    if(tool==='roles'){
      const cases=await request('/api/benchmarks/roles');
      if(seq!==reviewSequence) return;
      reviewBody.innerHTML='<p>Each experiment reruns the same input with one source withheld. Rank changes count surviving actions that move. The fallback row applies deadline ordering.</p>'+
        Object.entries(cases).map(([label,run])=>'<details><summary>'+safe(label)+'</summary><p>Full order · '+safe(run.full.join(' → '))+'</p>'+
        Object.entries(run.variants).map(([role,r])=>'<p><strong>'+safe(role)+'</strong> · '+r.rank_changes+' moved. Top five · '+safe(r.top_five.join(' → ') || 'None')+'</p>').join('')+'</details>').join('');
      return;
    }
    const data=await request('/api/benchmarks/scenario-b');
    if(seq!==reviewSequence) return;
    const rows=Object.entries(data.summary).map(([k,m])=>'<tr><th>'+safe(k.toUpperCase())+'</th><td>'+m.direct_found+'/'+m.direct_total+'</td><td>'+
      m.transitive_found+'/'+m.transitive_total+'</td><td>'+m.unannotated_candidates+'</td><td>'+m.candidates+'</td></tr>').join('');
    const cross=data.pairs.find(p=>p.pair.includes('RPT-B-0001') && p.pair.includes('RPT-B-0003'));
    reviewBody.innerHTML='<p>Saved CPU evaluation on ten burst reports. Explicit links were hidden during scoring. The official replay honors all supplied links.</p>'+
      '<table><thead><tr><th>Matcher</th><th>Direct</th><th>Transitive</th><th>Unannotated</th><th>Suggested</th></tr></thead><tbody>'+rows+'</tbody></table>'+
      '<p>Bangla–English repost · '+safe(cross.pair.join(' / '))+' · TF-IDF '+number(cross.tfidf,3)+' · ONNX '+number(cross.onnx,3)+'</p>';
  } catch(e){if(seq===reviewSequence) reviewBody.textContent=e.message;}
});

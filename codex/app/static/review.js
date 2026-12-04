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
reviewDialog.addEventListener('click', e => {
  const link = e.target.closest('[data-open-ref]');
  if (!link) return;
  const idx = Number(link.dataset.openRef);
  const details = Number.isInteger(idx) ? reviewDialog.querySelector('#handoff-ref-' + idx + ' details') : null;
  if (details) details.open = true;
});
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
  if(!b) return;
  const tool=b.dataset.reviewTool, target=snapshot.snapshot_id;
  const seq=showReview({handoff:'Bilingual shift handoff',compare:'What changed?',roles:'Role ablation',benchmark:'Scenario B · masked-link benchmark'}[tool]);
  try {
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

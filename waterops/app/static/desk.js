let snapshot;
let view = 'queue';
let selected;
let busy = false;
let historical = false;
let revisionList = [];
let auditFilter = 'all';
let lastCommand = '';
let inspectorTab = 'signals';
let rightPane = 'overview';
let heroMode = 'trend';
let dockTab = 'schedule';
let labTab = 'ingest';
let ablationFixture = 'Opening';
let cachedAblation = null;
let cachedBenchmark = null;
let demoCrewTags = {};
const queueFilters = {query:'', action:'', actionTitle:'', confidence:''};
const workspace = document.querySelector('#workspace');

const safe = value => String(value ?? '—').replace(/[&<>"']/g, char => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
}[char]));
const number = (value, digits = 1) => value == null ? '—' : Number(value).toFixed(digits);
const utc = value => value ? value.replace('T', ' ').replace(/:00Z$/, ' UTC').replace(/Z$/, ' UTC') : '—';
const age = minutes => minutes < 60 ? minutes + 'm' : Math.floor(minutes / 60) + 'h ' + minutes % 60 + 'm';
const pill = (label, mood = '') => '<span class="pill ' + mood + '">' + safe(label) + '</span>';
const control = (cmd, label, priority = '') => '<button type="button" class="btn ' + priority +
  '" data-command="' + safe(cmd) + '">' + safe(label) + '</button>';

const titles = {queue:'Shift priorities', cases:'Cases & lab'};
const factorLabels = {evidence:'Evidence', impact:'Service impact', sla:'SLA urgency', age:'Work-order age'};
const scenarios = [
  ['A','Billing spike','Jatrabari meter review'],
  ['B','Report flood','Dhanmondi verification-first'],
  ['C','Stale pressure','Separate sensor states by DMA'],
  ['B+C','Combined replay','Report surge and degraded pressure'],
  ['D','Combined stress','Persistent loss and demand growth'],
  ['E:closure','Repair recorded','Close the work order at 20:15 UTC'],
  ['E','Recovery reading','Close the order and advance to midnight'],
];
const times = new Intl.DateTimeFormat('en-GB', {dateStyle:'medium', timeStyle:'short', timeZone:'Asia/Dhaka'});
const banglaNumber = new Intl.NumberFormat('bn-BD', {maximumFractionDigits:2});
const banglaPlaces = {'DMA-GUL-014':'মোহাম্মদপুর বেড়িবাঁধ', 'DMA-MDP-007':'মিরপুর ১০', 'DMA-DHN-003':'ধানমন্ডি ২৭'};
const banglaActions = {
  acoustic:'শব্দ শনাক্তকারী যন্ত্র দিয়ে পাইপ পরীক্ষা করুন।', verify:'মিটার পরীক্ষা করুন বা মাঠ থেকে নতুন রিডিং নিন।',
  billing:'বিলের হিসাব ও মিটারের রিডিং মিলিয়ে দেখুন।', callback:'অভিযোগকারীদের সঙ্গে যোগাযোগ করে পরিস্থিতি যাচাই করুন।',
  telemetry:'সেন্সরের অবস্থা যাচাই করুন এবং নতুন রিডিং সংগ্রহ করুন।', demand:'চাহিদার বৃদ্ধি অব্যাহত আছে কি না দেখুন।',
  recovery:'পরবর্তী দৈনিক রিডিং দেখে পরিস্থিতি পর্যবেক্ষণ করুন।', review:'খোলা কাজের প্রমাণ ও দায়িত্ব যাচাই করুন।'
};

async function request(path, body) {
  const options = body === undefined ? {} : {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)};
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'The request could not be completed.');
  return data;
}

function notice(message) {
  const bar = document.querySelector('#notice');
  bar.textContent = message || '';
  bar.hidden = !message;
}

async function update(path, payload, command = '') {
  if (busy) return;
  busy = true;
  workspace.setAttribute('aria-busy', 'true');
  document.querySelector('.toolbar-controls')?.setAttribute('disabled', '');
  workspace.querySelectorAll('button').forEach(button => {button.disabled = true;});
  notice('');
  try {
    snapshot = await request(path, payload);
    lastCommand = command;
    if (view === 'cases') revisionList = await request('/api/snapshots');
  } catch (error) {
    notice(error.message);
  } finally {
    busy = false;
    workspace.setAttribute('aria-busy', 'false');
    if (snapshot) render();
  }
}

function byDma(dma) {
  return snapshot.areas.find(area => area.dma_id === dma);
}

function confidencePill(row) {
  return pill(row.review_required ? row.confidence + ' · review' : row.confidence,
    row.review_required || row.confidence === 'low' ? 'warn' : '');
}

function pressurePill(status) {
  return pill('Pressure ' + status, status === 'stale' || status === 'offline' ? 'warn' : (status === 'live' ? 'cyan' : 'neutral'));
}

function renderTopHeader() {
  const titleEl = document.querySelector('#view-title');
  if (titleEl) titleEl.textContent = titles[view] || 'Shift priorities';

  document.querySelectorAll('.nav-rail [data-view]').forEach(button => {
    if (button.dataset.view === view) button.setAttribute('aria-current', 'page');
    else button.removeAttribute('aria-current');
  });

  const roleNames = {temporal:'Temporal', pressure:'Pressure', citizen:'Reports',
    impact:'Impact', ranker:'Ranker'};
  const roleFull = {temporal:'Temporal / NRW baseline', pressure:'Pressure & sensor freshness',
    citizen:'Citizen reports & ONNX', impact:'Impact, SLA & crews', ranker:'Priority ranker'};
  const badges = Object.entries(roleNames).map(([key, name]) => {
    const working = snapshot.role_health?.[key] ?? !(snapshot.unavailable_roles || []).includes(key);
    const label = working ? 'Online' : (key === 'ranker' ? 'Fallback active' : 'Unavailable');
    return '<span class="role-chip' + (working ? '' : ' down') + '" title="' + safe(roleFull[key] + ' · ' + label) + '">' +
      '<span class="role-light ' + (working ? 'up' : 'down') + '" aria-hidden="true"></span>' +
      '<span>' + safe(name) + '</span></span>';
  }).join('');
  document.querySelector('#role-health-top').innerHTML =
    '<span class="role-health-title">Role health</span>' + badges;

  const roster = snapshot.crew_capacity || [];
  const used = roster.reduce((sum, c) => sum + (c.jobs_used || 0), 0);
  const cap = roster.reduce((sum, c) => sum + (c.capacity || 0), 0);
  document.querySelector('#clock-pill').textContent = utc(snapshot.as_of);
  document.querySelector('#top-popups').innerHTML =
    '<button type="button" class="header-btn" data-review-tool="crews">Crew capacity · ' + used + '/' + cap + '</button>' +
    '<button type="button" class="header-btn accent" data-review-tool="dmas">All 8 DMAs</button>';

  const degraded = snapshot.unavailable_roles?.length ||
    snapshot.areas.some(area => ['stale','offline'].includes(area.pressure.status));
  const status = document.querySelector('#live-status');
  status.textContent = historical ? 'Historical snapshot' : degraded ? 'Degraded operation' : 'Desk online';
  status.classList.toggle('warn', Boolean(degraded || historical));

  const searchInput = document.querySelector('#global-search');
  if (searchInput && document.activeElement !== searchInput && searchInput.value !== queueFilters.query) {
    searchInput.value = queueFilters.query;
  }
}

function render() {
  if (!snapshot) return;
  document.title = titles[view] + ' · Water Operations';
  document.querySelector('#version').textContent = 'Policy ' + snapshot.policy_version + ' · Snapshot ' + snapshot.snapshot_id;
  renderTopHeader();

  const roles = snapshot.unavailable_roles || [];
  const verification = snapshot.entries.filter(row => row.review_required).length;
  const offline = snapshot.areas.filter(area => area.pressure.status === 'offline').length;
  const stale = snapshot.areas.filter(area => area.pressure.status === 'stale').length;
  const feedLabel = stale || offline ? stale + ' stale · ' + offline + ' offline' : 'Nominal / Unknown';

  document.querySelector('#overview').innerHTML =
    (historical ? '<div class="historical-banner"><strong>Historical snapshot · read only</strong><span>' +
      safe(snapshot.snapshot_id) + '</span>' + control('latest', 'Return to current shift', 'primary') + '</div>' : '') +
    '<div class="kpi-ribbon"><div class="mini-stats">' +
    '<div class="mini-stat"><span>Ingest</span><strong>' + safe(snapshot.ingest_status === 'ok' ? 'Healthy' : snapshot.ingest_status) +
    '</strong><small>' + safe(roles.length ? roles.length + ' role(s) down' : 'All evidence active') + '</small></div>' +
    '<div class="mini-stat"><span>Acoustic Crews</span><strong>' + snapshot.available_acoustic_crews.length +
    '</strong><small>' + safe(snapshot.available_acoustic_crews.join(', ') || 'None free') + '</small></div>' +
    '<div class="mini-stat"><span>Ranked Actions</span><strong>' + snapshot.entries.length +
    '</strong><small>' + verification + ' review gate</small></div>' +
    '<div class="mini-stat"><span>Feeds</span><strong>' + safe(feedLabel) + '</strong></div>' +
    '</div><div>' + control('latest', historical ? 'Current shift' : 'Refresh', 'quiet') + '</div></div>';

  renderToolbar();
  workspace.setAttribute('aria-busy', 'false');
  if (view === 'queue') renderQueue();
  else renderOperationsStudio();
}

function renderToolbar() {
  document.querySelector('#replay-toolbar').innerHTML =
    '<section class="replay-strip" aria-label="Scenario replay controls">' +
    '<span class="replay-strip-label">Scenario Replays</span>' +
    '<fieldset class="toolbar-controls"' + (historical ? ' disabled' : '') + '>' +
    scenarios.map(([id, title]) => {
      const active = id === 'B+C'
        ? (snapshot.replays.includes('B') && snapshot.replays.includes('C'))
        : (id === 'E:closure' ? lastCommand === 'E:closure' : snapshot.replays.includes(id));
      return control(id, 'Replay ' + id + ' · ' + title, active ? 'primary' : 'quiet');
    }).join('') +
    control('reset', 'Reset demo', 'quiet') +
    '</fieldset></section>';

  const count = snapshot.changes.length;
  const isScenario = scenarios.some(([id]) => id === lastCommand);
  document.querySelector('#replay-notice').innerHTML = isScenario && !historical ?
    '<div class="replay-result">' + pill('Replay ' + lastCommand, 'cyan') +
    '<span>' + (count ? count + ' ranked action' + (count === 1 ? '' : 's') + ' with changes' : 'No ranking changes') +
    '</span><button type="button" class="text-button" data-view="cases">View replay results</button></div>' : '';
}

function activeSelection(entries) {
  const current = entries.find(row => row.id === selected);
  const chosen = current || (!snapshot.areas.some(area => 'area:' + area.dma_id === selected) ? entries[0] : null);
  if (chosen) selected = chosen.id;
  const area = snapshot.areas.find(item => item.dma_id === chosen?.dma_id || 'area:' + item.dma_id === selected) || snapshot.areas[0];
  return {chosen, area};
}

function renderQueueCards(entries) {
  const query = queueFilters.query.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const filtered = entries.filter(row => {
    const text = (row.name + ' ' + row.dma_id + ' ' + row.title + ' ' + (row.wo_id || '')).toLowerCase();
    return query.every(word => text.includes(word)) &&
      (!queueFilters.action || row.action === queueFilters.action) &&
      (!queueFilters.confidence || (queueFilters.confidence === 'review' ? row.review_required : row.confidence === queueFilters.confidence));
  });
  const countEl = document.querySelector('#queue-count');
  if (countEl) countEl.textContent = filtered.length + ' of ' + entries.length + ' actions';
  const clearEl = document.querySelector('[data-clear-queue]');
  if (clearEl) clearEl.hidden = !(query.length || queueFilters.action || queueFilters.confidence);

  const listEl = document.querySelector('#queue-results');
  if (!listEl) return;
  listEl.innerHTML = filtered.map(row => {
    const area = byDma(row.dma_id);
    const t = area.temporal;
    const linked = area.work_orders.find(order => order.wo_id === row.wo_id);
    const pct = row.score != null ? Math.max(10, Math.min(100, Number(row.score))) : 35;
    const fillTone = (row.review_required || row.confidence === 'low') ? 'amber' : (pct >= 70 ? '' : 'cyan');
    const rowHeld = row.action === 'acoustic' && (row.review_required || row.case?.work_block);
    const crewText = row.case?.crew_id ? 'Assigned · ' + row.case.crew_id :
      (!historical && !rowHeld && demoCrewTags[row.id] ? 'Demo assigned · ' + demoCrewTags[row.id] :
        (row.eligible_crews.length ? row.eligible_crews.join(', ') :
          (row.case?.owner || linked?.assignee_role || (row.review_required ? 'Hold · verification required' : 'Review queue'))));
    return '<button type="button" class="dispatch-card' + (row.id === selected ? ' selected' : '') +
      '" data-select="' + safe(row.id) + '" aria-pressed="' + (row.id === selected) + '">' +
      '<div class="dc-top"><span class="dc-id-group"><span class="dc-code">#' + row.rank + ' · ' + safe(row.dma_id) +
      '</span>' + confidencePill(row) + '</span><span class="dc-score">' + (row.fallback ? '—' : number(row.score, 2)) + '</span></div>' +
      '<div class="dc-route">' + safe(row.name) + ' → ' + safe(row.title) + '</div>' +
      '<div class="dc-meta"><span>Gap ' + number(t.gap) + ' kL/d · Night ' + number(t.latest?.night_flow_kl_h) +
      ' kL/h</span><span>' + (row.sla_hours == null ? '—' : 'SLA ' + number(row.sla_hours, 0) + 'h') + '</span></div>' +
      '<div class="dc-crew"><span>' + safe(crewText) + '</span><span class="muted">Pressure ' + safe(area.pressure.status) + '</span></div>' +
      '<div class="hatch-meter" aria-hidden="true"><div class="hatch-fill ' + fillTone + '" style="width:' + pct.toFixed(1) + '%"></div></div>' +
      '</button>';
  }).join('') || '<p class="small muted" style="padding:10px 0">' + (entries.length ? 'No actions match these filters.' : 'No ranked actions.') + '</p>';
}

function scheduleDock(entries) {
  const roster = snapshot.crew_capacity || [];
  const baseStart = Date.UTC(2025, 11, 1, 2, 0, 0);
  const windowSpanMs = 24 * 3600 * 1000;
  const axisHours = Array.from({length: 12}, (_, i) => ((2 + i * 2) % 24).toString().padStart(2, '0') + ':00');
  const nowMs = Date.parse(snapshot.as_of);
  const nowPct = Math.max(0, Math.min(99.5, ((nowMs - baseStart) / windowSpanMs) * 100));

  const ganttRows = roster.map(crew => {
    const s = Math.max(baseStart, Date.parse(crew.shift_start));
    const e = Math.min(baseStart + windowSpanMs, Date.parse(crew.shift_end));
    const left = Math.max(0, ((s - baseStart) / windowSpanMs) * 100);
    const width = Math.max(6, ((e - s) / windowSpanMs) * 100);
    const cls = crew.active_case_id ? 'assigned' :
      (crew.availability === 'available' ? 'available' :
        (crew.availability === 'roster_busy' || crew.availability === 'capacity_reached' ? 'busy' : 'off'));
    const barLabel = crew.active_case_id ? crew.active_case_id : (crew.crew_id + ' · ' + crew.jobs_used + '/' + crew.capacity);
    return '<div class="gantt-row">' +
      '<button type="button" class="gantt-crew-btn" data-review-tool="crews"><strong>' + safe(crew.crew_id) +
      '</strong><small>' + safe(crew.crew_name) + '</small></button>' +
      '<div class="gantt-track"><button type="button" class="gantt-bar ' + cls + '" data-review-tool="crews" style="left:' +
      left.toFixed(2) + '%;width:' + width.toFixed(2) + '%">' +
      '<span>' + safe(barLabel) + '</span><span>' + safe(crew.availability.replaceAll('_', ' ')) + '</span></button></div></div>';
  }).join('');

  const candidates = [...new Map(entries.filter(row => row.action === 'acoustic').map(row => [row.dma_id, row])).values()].slice(0, 2);
  const next = candidates.find(row => row.eligible_crews.length) || entries.find(row => row.action === 'acoustic' && row.eligible_crews.length);
  const compareCards = candidates.map(row => {
    const area = byDma(row.dma_id);
    const selectedCard = selected === row.id;
    return '<article class="crew-card' + (selectedCard ? ' current' : '') + '"><div class="crew-card-head">' +
      '<span class="crew-rank">Rank ' + row.rank + '</span>' + confidencePill(row) + '</div>' +
      '<h3>' + safe(row.name) + '</h3><span class="mono muted">' + safe(row.dma_id) + '</span>' +
      '<dl class="crew-values"><div><dt>Priority</dt><dd>' + (row.fallback ? '—' : number(row.score, 2)) + '</dd></div>' +
      '<div><dt>Balance gap</dt><dd>' + number(area.temporal.gap) + ' <small>kL/d</small></dd></div>' +
      '<div><dt>Night flow</dt><dd>' + number(area.temporal.latest?.night_flow_kl_h) + ' <small>kL/h</small></dd></div></dl>' +
      '<p class="crew-context">' + safe(area.sites.map(site => site.site_type).join(' · ') || 'No listed critical sites') +
      ' · SLA ' + safe(row.sla_hours == null ? '—' : number(row.sla_hours, 0) + 'h') + '</p>' +
      '<dl class="crew-factors">' + Object.entries({evidence:'Evidence',impact:'Impact',sla:'SLA',age:'Age'}).map(([key, label]) =>
        '<div><dt>' + label + '</dt><dd>' + number(row.contributions[key], 2) + '</dd></div>').join('') + '</dl>' +
      '<div class="crew-card-foot"><span class="' + (row.eligible_crews.length ? 'accent-text' : 'muted') + '">' +
      safe(row.eligible_crews.join(', ') || (row.review_required ? 'Verification before assignment' : 'No eligible crew')) +
      '</span><button type="button" class="text-button" data-select="' + safe(row.id) + '">Inspect</button></div></article>';
  }).join('');

  return '<section class="panel schedule-dock" aria-label="Shift crew schedule and comparison">' +
    '<div class="schedule-toolbar"><div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap">' +
    '<h2>' + (dockTab === 'schedule' ? 'Shift Crew Schedule' : 'Acoustic Crew Comparison') + '</h2>' +
    '<span class="small muted">' + (dockTab === 'schedule' ?
      'UTC window 02:00 – 02:00+ · ' + (next ? 'Next eligible ' + safe(next.eligible_crews.join(', ')) : 'No eligible acoustic assignment') :
      (next ? 'Next eligible assignment ' + safe(next.name + ' · ' + next.eligible_crews.join(', ')) : 'No acoustic assignment currently eligible')) +
    '</span></div>' +
    '<div class="seg-tabs" style="margin-top:0">' +
    '<button type="button" class="seg-tab' + (dockTab === 'schedule' ? ' active' : '') + '" data-dock-tab="schedule">Crew Timeline</button>' +
    '<button type="button" class="seg-tab' + (dockTab === 'compare' ? ' active' : '') + '" data-dock-tab="compare">Acoustic Comparison</button>' +
    '</div></div>' +
    (dockTab === 'schedule' ?
      '<div class="gantt-wrap"><div class="gantt-inner">' +
      '<div class="gantt-axis"><span class="small muted">Shift Roster (UTC)</span>' +
      '<div class="gantt-hours">' + axisHours.map(h => '<span>' + h + '</span>').join('') + '</div></div>' +
      '<div class="gantt-rows">' + ganttRows +
      '<div class="gantt-now-line" style="left:calc(165px + (100% - 165px) * ' + (nowPct / 100).toFixed(4) + ')"><span class="gantt-now-tag">NOW</span></div>' +
      '</div></div></div>' :
      (compareCards ? '<div class="crew-grid">' + compareCards + '</div>' : '<p class="small muted">No acoustic candidates in this snapshot.</p>')) +
    '</section>';
}

function renderQueue() {
  const entries = snapshot.entries;
  const {chosen, area} = activeSelection(entries);
  if (mapState.centerLon === null) resetMapViewport();

  const option = (value, label, selection) => '<option value="' + safe(value) + '"' +
    (value === selection ? ' selected' : '') + '>' + safe(label) + '</option>';
  const actionOptions = new Map(entries.map(row => [row.action, row.title]));
  if (queueFilters.action && !actionOptions.has(queueFilters.action)) actionOptions.set(queueFilters.action, queueFilters.actionTitle);

  const quickTabs = [
    ['all', 'All'],
    ['acoustic', 'Acoustic'],
    ['callback', 'Callback'],
    ['review', 'Review']
  ].map(([k, label]) => {
    const active = (k === 'all' && !queueFilters.action && !queueFilters.confidence) ||
      (k === 'review' && queueFilters.confidence === 'review') ||
      (queueFilters.action === k && queueFilters.confidence !== 'review');
    return '<button type="button" class="seg-tab' + (active ? ' active' : '') + '" data-queue-tab="' + k + '">' + label + '</button>';
  }).join('');

  const leftCol = '<div class="bento-left"><section class="panel queue-panel">' +
    '<div class="panel-head"><h2>Action queue</h2>' +
    pill(snapshot.outage === 'ranker' ? 'Fallback order' : 'Priority order', snapshot.unavailable_roles?.length ? 'warn' : 'cyan') +
    '</div>' +
    '<div class="seg-tabs" role="tablist" aria-label="Quick queue filters">' + quickTabs + '</div>' +
    '<div class="queue-subfilters">' +
    '<select id="queue-action" aria-label="Filter by action type">' + option('', 'All action types', queueFilters.action) +
    [...actionOptions].sort((a, b) => a[1].localeCompare(b[1])).map(([key, label]) => option(key, label, queueFilters.action)).join('') +
    '</select><select id="queue-confidence" aria-label="Filter by confidence">' +
    [['','Any confidence'],['high','High'],['medium','Medium'],['low','Low'],['review','Review required']]
      .map(([key, label]) => option(key, label, queueFilters.confidence)).join('') +
    '</select></div>' +
    '<div class="queue-count"><span id="queue-count" role="status"></span>' +
    '<button type="button" class="text-button" data-clear-queue>Clear filters</button></div>' +
    '<div id="queue-results" class="queue-list"></div>' +
    (snapshot.unresolved_reports.length ? '<details><summary>Reports awaiting location review (' +
      snapshot.unresolved_reports.length + ')</summary>' + snapshot.unresolved_reports.map(report =>
      '<div class="rowline"><strong>' + safe(report.text) + '</strong><small>' +
      safe(report.review_reason) + '</small></div>').join('') + '</details>' : '') +
    '<div class="queue-footer-actions">' +
    '<button type="button" class="btn quiet" data-review-tool="dmas">All eight DMA records</button>' +
    '</div></section></div>';

  const centerCol = '<div class="bento-center"><section class="panel map-stage-panel" aria-label="Interactive Dhaka DMA command map">' +
    mapStageHtml(area, chosen) +
    '</section></div>';

  const rightCol = '<div class="bento-right"><section class="panel inspector-merged" id="evidence" aria-label="DMA Inspector and Evidence Drawer" tabindex="-1">' +
    (area ? evidence(area, chosen) : '<p class="muted">Select a DMA to open its evidence.</p>') +
    '</section></div>';

  workspace.innerHTML = '<div class="bento-cockpit">' + leftCol + centerCol + rightCol + '</div>' + scheduleDock(entries);

  renderQueueCards(entries);
  bindMapEvents(area);
  drawMap(area);
  if (area && rightPane === 'overview' && heroMode === 'trend') drawTrend(area.temporal.series);
  requestAnimationFrame(() => {
    drawMap(area);
    if (area && rightPane === 'overview' && heroMode === 'trend') drawTrend(area.temporal.series);
  });
}

const mapState = { zoom: 12, centerLon: null, centerLat: null, osm: true, hasTiles: false };
const osmTiles = new Map();

function mercX(lon, zoom) {
  return (lon + 180) / 360 * Math.pow(2, zoom) * 256;
}
function mercY(lat, zoom) {
  const s = Math.sin(lat * Math.PI / 180);
  return (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * Math.pow(2, zoom) * 256;
}
function unmercCenter(x, y, zoom) {
  const world = 256 * Math.pow(2, zoom);
  const lon = x / world * 360 - 180;
  const n = Math.PI - 2 * Math.PI * y / world;
  const lat = Math.atan(Math.sinh(n)) * 180 / Math.PI;
  return [Math.max(89.9, Math.min(90.9, lon)), Math.max(23.4, Math.min(24.2, lat))];
}
function resetMapViewport(width = 520, height = 490) {
  const areas = snapshot.areas;
  const lons = areas.map(a => a.centroid_lon);
  const lats = areas.map(a => a.centroid_lat);
  const minLon = Math.min(...lons), maxLon = Math.max(...lons);
  const minLat = Math.min(...lats), maxLat = Math.max(...lats);
  mapState.centerLon = (minLon + maxLon) / 2;
  mapState.centerLat = (minLat + maxLat) / 2;
  const dx = Math.max(1e-6, mercX(maxLon, 0) - mercX(minLon, 0));
  const dy = Math.max(1e-6, mercY(minLat, 0) - mercY(maxLat, 0));
  const zx = Math.log2((width - 100) / dx);
  const zy = Math.log2((height - 110) / dy);
  mapState.zoom = Math.max(11, Math.min(14.5, Math.min(zx, zy)));
}
function loadOsmTile(z, x, y) {
  const key = `${z}/${x}/${y}`;
  if (osmTiles.has(key)) return osmTiles.get(key);
  if (osmTiles.size > 256) osmTiles.delete(osmTiles.keys().next().value);
  const entry = { status: 'loading', img: null };
  osmTiles.set(key, entry);
  fetch(`/api/map-tiles/${z}/${x}/${y}.png`)
    .then(res => res.status === 200 ? res.blob() : null)
    .then(blob => blob ? createImageBitmap(blob) : null)
    .then(bmp => {
      if (bmp) {
        entry.status = 'ready';
        entry.img = bmp;
        mapState.hasTiles = true;
        if (view === 'queue' && snapshot) {
          const {area} = activeSelection(snapshot.entries);
          drawMap(area);
        }
      } else {
        entry.status = 'empty';
      }
    })
    .catch(() => { entry.status = 'empty'; });
  return entry;
}

function mapStageHtml(area, action) {
  const hudDot = ['stale', 'offline'].includes(area.pressure.status) ? 'warn' : '';
  return '<div class="map-viewport">' +
    '<div class="map-overlay-top">' +
    '<div class="map-legend-pill">' +
    '<span class="map-legend-dot"><i style="background:#0ea5e9"></i>Healthy DMA</span>' +
    '<span class="map-legend-dot"><i style="background:#a3e635"></i>Selected</span>' +
    '<span class="map-legend-dot"><i style="background:#f59e0b"></i>Stale / Hold</span>' +
    '<span class="map-legend-dot"><i style="background:#fbbf24;border-radius:0"></i>Critical Site</span>' +
    '</div>' +
    '<div class="map-float-controls">' +
    '<button type="button" class="btn quiet" data-map-action="in" aria-label="Zoom in">+</button>' +
    '<button type="button" class="btn quiet" data-map-action="out" aria-label="Zoom out">−</button>' +
    '<button type="button" class="btn quiet" data-map-action="reset">Reset</button>' +
    '<button type="button" class="btn quiet" data-map-action="osm" aria-pressed="' + mapState.osm + '">OSM Dark</button>' +
    '</div></div>' +
    '<canvas id="dma-map" aria-label="Interactive Dhaka DMA boundaries, OpenStreetMap basemap and critical sites"></canvas>' +
    '<div id="map-markers"></div>' +
    '<div class="map-hud-card">' +
    '<div class="map-hud-head"><div class="map-hud-title"><span class="dot ' + hudDot + '"></span><span>' +
    safe(area.name) + ' <span class="mono muted" style="white-space:nowrap">· ' + safe(area.dma_id) + '</span></span></div>' +
    confidencePill(action || {confidence:'low', review_required:false}) + '</div>' +
    '<div class="map-hud-grid">' +
    '<div><span>Balance Gap</span><strong>' + number(area.temporal.gap) + ' kL/d</strong></div>' +
    '<div><span>Night Flow</span><strong>' + number(area.temporal.latest?.night_flow_kl_h) + ' kL/h</strong></div>' +
    '<div><span>Pressure</span><strong>' + safe(area.pressure.status) + '</strong></div>' +
    '<div><span>SLA / Sites</span><strong>' + safe(action?.sla_hours != null ? number(action.sla_hours, 0) + 'h' : '—') +
    ' · ' + area.sites.length + ' sites</strong></div>' +
    '</div></div>' +
    '<div id="map-attribution" class="map-attribution-badge">' +
    (mapState.osm && mapState.hasTiles ? '© OpenStreetMap · Dark vector filter' : 'Offline tactical Dhaka grid') +
    '</div></div>';
}

function bindMapEvents(area) {
  const canvas = document.querySelector('#dma-map');
  if (!canvas) return;
  let drag = null;
  canvas.addEventListener('pointerdown', e => {
    drag = { x: e.clientX, y: e.clientY, cx: mercX(mapState.centerLon, mapState.zoom), cy: mercY(mapState.centerLat, mapState.zoom) };
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove', e => {
    if (!drag) return;
    const [lon, lat] = unmercCenter(drag.cx - (e.clientX - drag.x), drag.cy - (e.clientY - drag.y), mapState.zoom);
    mapState.centerLon = lon;
    mapState.centerLat = lat;
    drawMap(area);
  });
  canvas.addEventListener('pointerup', e => { drag = null; try { canvas.releasePointerCapture(e.pointerId); } catch {} });
  canvas.addEventListener('wheel', e => {
    e.preventDefault();
    mapState.zoom = Math.max(10.5, Math.min(16, mapState.zoom + (e.deltaY < 0 ? 0.5 : -0.5)));
    drawMap(area);
  }, { passive: false });
}

function drawMap(active) {
  const canvas = document.querySelector('#dma-map');
  const markers = document.querySelector('#map-markers');
  if (!canvas || !markers) return;
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  if (!width || !height) return;
  const scale = window.devicePixelRatio || 1;
  canvas.width = width * scale;
  canvas.height = height * scale;
  const ctx = canvas.getContext('2d');
  ctx.scale(scale, scale);

  const areas = snapshot.areas;
  const cx = mercX(mapState.centerLon, mapState.zoom);
  const cy = mercY(mapState.centerLat, mapState.zoom);
  const point = (lon, lat) => [width / 2 + mercX(lon, mapState.zoom) - cx, height / 2 + mercY(lat, mapState.zoom) - cy];

  ctx.fillStyle = '#141820';
  ctx.fillRect(0, 0, width, height);

  let drewOsm = false;
  if (mapState.osm) {
    const z = Math.min(16, Math.max(10, Math.round(mapState.zoom)));
    const tilePx = 256 * Math.pow(2, mapState.zoom - z);
    const n = 1 << z;
    const leftX = (cx - width / 2) / tilePx;
    const rightX = (cx + width / 2) / tilePx;
    const topY = (cy - height / 2) / tilePx;
    const botY = (cy + height / 2) / tilePx;
    ctx.save();
    try {
      ctx.filter = 'grayscale(0.88) invert(0.84) hue-rotate(195deg) brightness(1.18) contrast(1.12)';
      for (let tx = Math.max(0, Math.floor(leftX)); tx <= Math.min(n - 1, Math.floor(rightX)); tx++) {
        for (let ty = Math.max(0, Math.floor(topY)); ty <= Math.min(n - 1, Math.floor(botY)); ty++) {
          const entry = loadOsmTile(z, tx, ty);
          if (entry.status === 'ready' && entry.img) {
            const sx = width / 2 + tx * tilePx - cx;
            const sy = height / 2 + ty * tilePx - cy;
            ctx.drawImage(entry.img, sx, sy, tilePx + 0.5, tilePx + 0.5);
            drewOsm = true;
          }
        }
      }
    } finally {
      ctx.restore();
    }
    if (drewOsm) {
      ctx.fillStyle = 'rgba(14, 24, 38, 0.14)';
      ctx.fillRect(0, 0, width, height);
    }
  }

  const attr = document.querySelector('#map-attribution');
  if (attr) attr.textContent = drewOsm ? '© OpenStreetMap · Dark vector filter' : 'Offline tactical Dhaka grid';

  if (!drewOsm) {
    ctx.strokeStyle = 'rgba(148, 163, 184, 0.09)';
    ctx.lineWidth = 1;
    for (let x = width / 2 % 38; x < width; x += 38) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, height); ctx.stroke();
    }
    for (let y = height / 2 % 38; y < height; y += 38) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(width, y); ctx.stroke();
    }
  }

  // Draw glowing trunk lines from active DMA to neighboring DMAs (Maestro corridor look)
  const [ax, ay] = point(active.centroid_lon, active.centroid_lat);
  ctx.save();
  for (const area of areas) {
    if (area.dma_id === active.dma_id) continue;
    const [bx, by] = point(area.centroid_lon, area.centroid_lat);
    ctx.strokeStyle = 'rgba(14, 165, 233, 0.16)';
    ctx.lineWidth = 1.4;
    ctx.setLineDash([4, 5]);
    ctx.beginPath();
    ctx.moveTo(ax, ay);
    ctx.lineTo(bx, by);
    ctx.stroke();
  }
  ctx.restore();

  // Draw active DMA spotlight halo
  const halo = ctx.createRadialGradient(ax, ay, 4, ax, ay, 66);
  halo.addColorStop(0, 'rgba(34, 211, 238, 0.34)');
  halo.addColorStop(0.5, 'rgba(14, 165, 233, 0.12)');
  halo.addColorStop(1, 'rgba(14, 165, 233, 0)');
  ctx.fillStyle = halo;
  ctx.beginPath();
  ctx.arc(ax, ay, 66, 0, Math.PI * 2);
  ctx.fill();

  // Supplied DMA GeoJSON boundary polygons
  for (const feature of snapshot.boundaries?.features || []) {
    const geometry = feature.geometry;
    const polygons = geometry.type === 'MultiPolygon' ? geometry.coordinates : [geometry.coordinates];
    for (const rings of polygons) {
      ctx.beginPath();
      for (const ring of rings) {
        ring.forEach(([lon, lat], index) => {
          const [x,y] = point(lon, lat);
          if (index === 0) ctx.moveTo(x,y);
          else ctx.lineTo(x,y);
        });
        ctx.closePath();
      }
      ctx.fillStyle = 'rgba(56, 189, 248, 0.16)';
      ctx.strokeStyle = '#38bdf8';
      ctx.lineWidth = 2;
      ctx.fill('evenodd');
      ctx.stroke();
    }
  }

  // Critical sites
  ctx.strokeStyle = '#f59e0b';
  ctx.lineWidth = 2;
  for (const site of areas.flatMap(area => area.sites)) {
    const [x,y] = point(site.lon, site.lat);
    ctx.beginPath(); ctx.moveTo(x-4,y); ctx.lineTo(x+4,y);
    ctx.moveTo(x,y-4); ctx.lineTo(x,y+4); ctx.stroke();
  }

  ctx.fillStyle = '#94a3b8';
  ctx.font = '600 11px Inter, sans-serif';
  ctx.fillText('N ↑', width - 30, height - 42);

  markers.innerHTML = areas.map(area => {
    const [x,y] = point(area.centroid_lon, area.centroid_lat);
    const mood = ['stale','offline'].includes(area.pressure.status) ? 'warn' : '';
    return '<button type="button" class="map-marker ' + mood + (area.dma_id === active.dma_id ? ' selected' : '') +
      '" data-map="' + safe(area.dma_id) + '" style="left:' + x + 'px;top:' + y + 'px" aria-label="' +
      safe(area.name + ' · ' + area.pressure.status) + '" title="' + safe(area.name + ' · ' + area.pressure.status) + '"></button>';
  }).join('');
}

function dmaWireframeSvg(area) {
  const t = area.temporal;
  const h = area.pressure;
  const accentStroke = ['stale', 'offline'].includes(h.status) ? '#f59e0b' : '#22d3ee';
  return '<svg class="hydraulic-wireframe" viewBox="0 0 360 148" role="img" aria-label="DMA hydraulic schematic">' +
    '<defs><linearGradient id="pipeGlow" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stop-color="#0ea5e9" stop-opacity="0.3"/>' +
    '<stop offset="55%" stop-color="' + accentStroke + '" stop-opacity="0.95"/><stop offset="100%" stop-color="#a3e635" stop-opacity="0.8"/></linearGradient></defs>' +
    '<path d="M18 32 H342 M18 116 H342" stroke="rgba(255,255,255,0.06)" stroke-width="1"/>' +
    '<path d="M24 74 H92 L118 46 H222 L248 74 H336" fill="none" stroke="url(#pipeGlow)" stroke-width="2.5" stroke-linejoin="round"/>' +
    '<path d="M118 46 V102 H222 V46" fill="rgba(14,165,233,0.05)" stroke="rgba(255,255,255,0.22)" stroke-width="1.2" stroke-dasharray="4 3"/>' +
    '<rect x="20" y="58" width="60" height="32" rx="5" fill="#0b0d11" stroke="rgba(255,255,255,0.2)"/>' +
    '<text x="50" y="72" fill="#828b9c" font-size="7.5" text-anchor="middle">INFLOW</text>' +
    '<text x="50" y="83" fill="#f3f5f8" font-size="8.5" font-weight="700" text-anchor="middle">' + safe(number(t.latest?.inflow_kl)) + ' kL</text>' +
    '<rect x="128" y="54" width="84" height="40" rx="6" fill="#111317" stroke="' + accentStroke + '" stroke-width="1.4"/>' +
    '<text x="170" y="69" fill="#22d3ee" font-size="7.5" font-weight="700" text-anchor="middle">' + safe(area.dma_id) + '</text>' +
    '<text x="170" y="83" fill="#f3f5f8" font-size="9" font-weight="700" text-anchor="middle">Gap ' + safe(number(t.gap)) + ' kL/d</text>' +
    '<rect x="260" y="58" width="76" height="32" rx="5" fill="#0b0d11" stroke="#a3e635" stroke-opacity="0.5"/>' +
    '<text x="298" y="72" fill="#828b9c" font-size="7.5" text-anchor="middle">NIGHT FLOW</text>' +
    '<text x="298" y="83" fill="#a3e635" font-size="8.5" font-weight="700" text-anchor="middle">' + safe(number(t.latest?.night_flow_kl_h)) + ' kL/h</text>' +
    '<circle cx="170" cy="116" r="5" fill="#0b0d11" stroke="' + accentStroke + '" stroke-width="2"/>' +
    '<text x="170" y="135" fill="#828b9c" font-size="8" text-anchor="middle">Pressure: ' + safe(h.status) + ' · Reports: ' + area.reports.raw + ' raw (' + Object.keys(area.reports.groups).length + ' grp)</text>' +
    '</svg>';
}

function banglaBrief(area, action) {
  if (!action) return '';
  const {reports, temporal} = area;
  const readings = temporal.latest;
  const phrases = [];
  if (action.action === 'callback' && reports.raw) {
    phrases.push('গত ছয় ঘণ্টায় ' + banglaNumber.format(reports.raw) + 'টি অভিযোগ এসেছে।');
    if (reports.explicit_links) phrases.push(banglaNumber.format(reports.explicit_links) + 'টি অভিযোগ আগের অভিযোগের সঙ্গে যুক্ত।');
  }
  if (readings?.night_flow_kl_h != null) {
    phrases.push('শেষ রিডিংয়ে রাতের প্রবাহ ' + banglaNumber.format(readings.night_flow_kl_h) + ' কিলোলিটার/ঘণ্টা।');
  }
  if (action.review_required) phrases.push('মানব যাচাই প্রয়োজন।');
  return '<details lang="bn" open><summary>বাংলায় সংক্ষিপ্ত নির্দেশনা</summary><p class="small" style="margin-top:5px"><strong>' +
    safe(banglaPlaces[area.dma_id] || area.name) + '</strong> · ' + safe([...phrases, action.action === 'acoustic' && (action.review_required || action.case?.work_block) ? 'মাঠের কাজ স্থগিত। নতুন রিডিং ও ক্রুর অনুমোদন যাচাই করুন।' : banglaActions[action.action]].join(' ')) + '</p></details>';
}

function evidenceSignals(area, action) {
  const {temporal:t, pressure:h, reports:r} = area;
  const support = [];
  const gaps = [];
  if (t.high_flow) support.push('Minimum night flow rose ' + number(t.delta_flow) + ' kL/h above the baseline.');
  if (t.high_gap) support.push('The water-balance gap widened by ' + number(t.delta_gap) + ' kL/d.');
  if (t.persistent) support.push('At least one elevated signal persisted across consecutive observation days.');
  if (h.corroborates) support.push('A recent open pressure event corroborates the investigation.');
  if (r.service_groups) support.push(r.service_groups + ' resolved water-service report groups in the last six hours.');
  if (t.billing) gaps.push('A billing flag can distort the gap and requires meter reconciliation.');
  if (t.demand) gaps.push('Inflow and consumption rose together. Demand growth remains an alternative explanation.');
  if (t.flat && r.service_groups) gaps.push('The latest usable readings stayed within baseline thresholds despite complaints.');
  if (h.status === 'unknown') gaps.push('Current pressure-feed status is unavailable.');
  if (['stale', 'offline'].includes(h.status)) gaps.push('The pressure feed is ' + h.status + '. Review the last-live time before field work.');
  const flags = [...(t.latest?.data_quality_flags || []), ...(t.latest?.quality_overlay || [])];
  if (flags.some(flag => ['stale','estimated','interpolated'].includes(flag))) gaps.push('Meter evidence is provisional due to its quality flags.');
  if (!t.latest) gaps.push('No meter readings are available for this DMA.');
  else if (t.gap == null) gaps.push('The water-balance gap is unavailable without a valid inflow reading.');
  if (t.baseline_generated > t.baseline_supplied) gaps.push('Generated days make up most of the eligible baseline.');
  if (snapshot.unavailable_roles?.length) gaps.push('Decision input unavailable: ' + snapshot.unavailable_roles.join(', ') + '.');
  if (action?.case?.work_block) gaps.push(action.case.work_block);
  const panel = (title, lines, kind, empty) => '<div class="signal-card ' + kind + '"><h4>' + title +
    '</h4>' + (lines.length ? '<ul class="list">' + lines.map(line => '<li>' + safe(line) + '</li>').join('') +
      '</ul>' : '<p class="muted">' + empty + '</p>') + '</div>';
  return '<div class="signal-grid">' +
    panel('Supporting signals', support, 'support', 'No corroborating signals in this snapshot.') +
    panel('Conflicts and uncertainty', gaps, 'caution', 'No material gaps surfaced in this snapshot.') + '</div>';
}

function recentMeasurements(series) {
  return '<details><summary>Measurement history and provenance</summary><div class="table-scroll"><table class="history-table">' +
    '<thead><tr><th scope="col">Observed UTC</th><th scope="col">Night flow</th><th scope="col">Balance gap</th><th scope="col">Source</th></tr></thead><tbody>' +
    series.slice(-8).reverse().map(row => '<tr><td>' + safe(utc(row.ts)) + '</td><td>' +
      number(row.night_flow_kl_h) + ' kL/h</td><td>' + number(row.balance_gap) + ' kL/d</td><td>' +
      safe(row.origin) + '</td></tr>').join('') + '</tbody></table></div></details>';
}

function referenceValue(field, value) {
  const units = {metered_consumption_kl:'kL/d', inflow_kl:'kL/d', water_balance_gap_kl:'kL/d',
    night_flow_kl_h:'kL/h', pressure_kpa:'kPa', age_minutes:'min', sla_hours_remaining:'h',
    remaining_sla_at_replay_hours:'h'};
  if (value == null) return 'Unavailable';
  if (Array.isArray(value)) return value.join(' · ') || 'None';
  if (units[field]) return number(value) + ' ' + units[field];
  if (typeof value === 'string' && /^\d{4}-\d\d-\d\dT/.test(value)) return utc(value);
  return value;
}

function evidenceReferences(area, action) {
  const recorded = action?.evidence_refs || [];
  const historicalIds = [
    ['Meter observation', area.temporal.latest && area.dma_id + ' · ' + utc(area.temporal.latest.ts)],
    ['Pressure event', area.pressure.event?.event_id],
    ['Related work order', action?.wo_id],
  ].filter(([, id]) => id);
  const details = recorded.map(ref => '<details class="evidence-reference"><summary><span>' +
    safe(ref.kind) + '</span> <code>' + safe(ref.id) + '</code></summary><p class="small muted">' +
    safe(ref.usage + (ref.at ? ' · ' + utc(ref.at) : '')) + '</p><dl class="reference-fields">' +
    Object.entries(ref.fields).map(([field, value]) => '<div><dt><code>' + safe(field) + '</code></dt><dd>' +
      safe(referenceValue(field, value)) + '</dd></div>').join('') + '</dl></details>').join('');
  return '<details class="section"><summary>Evidence references' + (recorded.length ? ' · ' + recorded.length : '') +
    '</summary><p class="small muted" style="margin-top:5px">Snapshot <code>' + safe(snapshot.snapshot_id) + '</code></p>' +
    (details || '<dl class="sources small">' + historicalIds.map(([label, id]) => '<div><dt>' + safe(label) +
      '</dt><dd><code>' + safe(id) + '</code></dd></div>').join('') + '</dl>') + '</details>';
}

function diagnosticsSummary(diag) {
  if (!diag) {
    return '<p class="small muted">Statistical diagnostics unavailable in this snapshot.</p>';
  }
  const statusLabels = {ok:'Available', degraded:'Degraded · score withheld',
    insufficient_history:'Insufficient history', no_data:'No observations', unavailable:'Unavailable'};
  const mood = diag.status === 'ok' ? 'cyan' : 'warn';
  const provenance = diag.baseline_days + ' eligible baseline days (' + diag.baseline_supplied + ' supplied · ' +
    diag.baseline_generated + ' generated) · ' + diag.gap_baseline_days + ' gap points · ' +
    diag.cusum_observations + ' CUSUM observations';
  const forest = diag.isolation_forest_outlier == null ? 'Unavailable' :
    (diag.isolation_forest_outlier ? 'Outlier' : 'In-range') + ' (score ' + number(diag.isolation_forest_score, 4) +
    (diag.isolation_forest_features?.length ? ' · ' + diag.isolation_forest_features.join(', ') : '') + ')';
  return '<div class="panel-head"><p class="small muted">' + safe(provenance) + '</p>' +
    pill(statusLabels[diag.status] || diag.status, mood) + '</div>' +
    (diag.effective_flags?.length ? '<p class="small muted">Effective flags · ' + safe(diag.effective_flags.join(' · ')) + '</p>' : '') +
    '<dl class="sources">' +
    '<div><dt>OLS night-flow slope</dt><dd>' + (diag.ols_slope_nf_per_day == null ? 'Unavailable' : number(diag.ols_slope_nf_per_day, 4) + ' kL/h/day') + '</dd></div>' +
    '<div><dt>OLS balance-gap slope</dt><dd>' + (diag.ols_slope_gap_per_day == null ? 'Unavailable' : number(diag.ols_slope_gap_per_day, 4) + ' kL/d/day') + '</dd></div>' +
    '<div><dt>Upper CUSUM (night flow)</dt><dd>' + (diag.cusum_nf_sigma == null ? 'Unavailable' : number(diag.cusum_nf_sigma, 3) + ' σ') + '</dd></div>' +
    '<div><dt>IsolationForest (prior fit)</dt><dd>' + safe(forest) + '</dd></div>' +
    '</dl><p class="small muted" style="margin-top:6px">' + safe(diag.note) + '</p>';
}

function evidence(area, action) {
  const t = area.temporal;
  const r = area.reports;
  const h = area.pressure;
  const current = t.latest;
  const baseline = (t.baseline_supplied || 0) + ' supplied · ' + (t.baseline_generated || 0) + ' generated days';
  const work = area.work_orders.map(order => '<li>' + safe(order.wo_id) + ' · ' + safe(order.status) + ' · ' +
    safe(order.assignee_role || 'Unassigned') + '</li>').join('');
  const factors = action ? ['evidence', 'impact', 'sla', 'age'].filter(k => action.contributions[k] != null).map(key => {
    const value = action.contributions[key];
    return '<div class="factor"><span>' + safe(factorLabels[key]) + '</span><meter class="factor-' + safe(key) +
      '" min="0" max="40" value="' + value + '" aria-label="' + safe(factorLabels[key]) + ' contribution">' +
      number(value, 2) + '</meter><strong>' + number(value, 2) + '</strong></div>';
  }).join('') : '';

  const chipRow = action ? '<div class="chip-factors">' +
    '<span class="factor-badge evidence">Evidence ' + number(action.contributions.evidence, 1) + '</span>' +
    '<span class="factor-badge impact">Impact ' + number(action.contributions.impact, 1) + '</span>' +
    '<span class="factor-badge sla">SLA ' + number(action.contributions.sla, 1) + '</span>' +
    '<span class="factor-badge age">Age ' + number(action.contributions.age, 1) + '</span>' +
    confidencePill(action) + '</div>' : '';

  const actionHeld = action && action.action === 'acoustic' && (action.review_required || action.case?.work_block);
  const headerHtml = '<div class="panel-head">' +
    '<div><span class="eyebrow">' + safe(area.dma_id) + '</span><h2>' + safe(area.name) + '</h2></div>' +
    '<div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;justify-content:flex-end">' + pressurePill(h.status) +
    (action ? '<button type="button" class="btn quiet" style="padding:4px 8px;font-size:0.7rem" data-review-tool="assign" data-key="' +
      safe(action.id) + '">' + safe(action.case?.crew_id ? 'Crew · ' + action.case.crew_id : (!historical && !actionHeld && demoCrewTags[action.id] ? 'Demo · ' + demoCrewTags[action.id] : 'Assign crew')) + '</button>' : '') +
    (action ? '<button type="button" class="btn primary" style="padding:4px 8px;font-size:0.7rem" data-review-tool="handoff" data-key="' +
      safe(action.id) + '">Handoff</button>' : '') +
    '</div></div>' +
    '<div class="inspector-top-switcher" role="tablist" aria-label="DMA inspector views">' +
    '<button type="button" class="seg-tab' + (rightPane === 'overview' ? ' active' : '') + '" data-right-pane="overview">DMA Overview</button>' +
    '<button type="button" class="seg-tab' + (rightPane === 'dispatch' ? ' active' : '') + '" data-right-pane="dispatch">Evidence &amp; Dispatch</button>' +
    '</div>';

  let bodyHtml = '';
  if (rightPane === 'overview') {
    bodyHtml = '<div class="inspector-stage"><div class="stage-tabs"><span class="small muted">' +
      (heroMode === 'trend' ? 'Night flow & gap trend' : 'DMA hydraulic wireframe') + '</span>' +
      '<div class="seg-tabs" style="margin-top:0">' +
      '<button type="button" class="seg-tab' + (heroMode === 'trend' ? ' active' : '') + '" data-hero-mode="trend">Trends</button>' +
      '<button type="button" class="seg-tab' + (heroMode === 'wireframe' ? ' active' : '') + '" data-hero-mode="wireframe">Schematic</button>' +
      '</div></div>' +
      (heroMode === 'trend' ?
        '<canvas id="night-trend" class="chart" role="img" aria-label="Night flow and balance gap"></canvas>' +
        '<div class="chart-legend"><span class="legend-flow">Night flow · kL/h</span><span class="legend-gap">Balance gap · kL/d</span><span class="legend-generated">Generated day</span></div>' :
        dmaWireframeSvg(area)) +
      '</div>' +
      '<div class="facts-2x2">' +
      '<div class="fact-cell"><span>Water-balance gap</span><strong>' + number(t.gap) + ' kL/d</strong></div>' +
      '<div class="fact-cell"><span>Minimum night flow</span><strong>' + number(current?.night_flow_kl_h) + ' kL/h</strong></div>' +
      '<div class="fact-cell"><span>Report groups</span><strong>' + Object.keys(r.groups).length + ' / ' + r.raw + '</strong></div>' +
      '<div class="fact-cell"><span>Baseline &amp; SLA</span><strong>' + safe(action?.sla_hours != null ? number(action.sla_hours, 0) + 'h' : '—') +
      ' · <small class="muted" style="font-weight:500">' + safe(t.baseline_supplied + 's/' + t.baseline_generated + 'g') + '</small></strong></div>' +
      '</div>' +
      (current?.quality_overlay ? '<p class="small">' + pill(current.quality_overlay.join(' · '), 'warn') +
        ' effective ' + safe(utc(current.quality_effective_at)) + '</p>' : '') +
      chipRow +
      (action ? '<div class="next"><div class="panel-head"><strong>' + safe(action.title) + '</strong>' +
        '<button type="button" class="text-button" data-right-pane="dispatch">Open Evidence &amp; Dispatch →</button></div>' +
        '<p>' + safe(action.reason) + '</p><small>' + safe(action.next_step) + '</small></div>' : '');
  } else {
    const tabsHtml = [
      ['signals', 'Signals'],
      ['diagnostics', 'Diagnostics'],
      ['reports', 'Reports & BN'],
      ['workflow', 'Case Action']
    ].map(([id, label]) => '<button type="button" class="seg-tab' + (inspectorTab === id ? ' active' : '') +
      '" data-inspector-tab="' + id + '">' + label + '</button>').join('');

    let tabContent = '';
    if (inspectorTab === 'signals') {
      tabContent = (action ? '<div class="next"><div class="panel-head"><strong>' + safe(action.title) + '</strong>' +
        confidencePill(action) + '</div><p>' + safe(action.reason) + '</p><small>' + safe(action.next_step) + '</small></div>' : '') +
        evidenceSignals(area, action) +
        '<details><summary>Pressure and service exposure</summary><p class="small">Physical diagnosis · ' +
        safe(area.physical_confidence) + '</p>' +
        h.sensors.map(sensor => '<p class="small">' + safe(sensor.sensor_id || 'Unidentified sensor') + ' · ' +
          safe(sensor.feed_status) + (sensor.observed_at ? ' as of ' + safe(utc(sensor.observed_at)) : '') +
          (sensor.last_live_at ? ' · last live ' + safe(utc(sensor.last_live_at)) + ' · ' + safe(age(sensor.age_minutes)) + ' ago' : ' · last live unknown') + '</p>').join('') +
        (h.event ? '<p class="small">' + safe(h.event.event_id) + ' · ' + safe(h.event.severity) + ' · ' +
          safe(h.event.pressure_kpa) + ' kPa</p>' : '') +
        '<p class="small">' + safe(area.sites.map(site => site.name).join(' · ') || 'No critical sites listed') + '</p></details>';
    } else if (inspectorTab === 'diagnostics') {
      tabContent = '<p class="small muted">Baseline: ' + safe(baseline) + '. Median night flow ' +
        number(t.flow_baseline, 2) + ' kL/h · median gap ' + number(t.gap_baseline, 2) + ' kL/d.</p>' +
        diagnosticsSummary(t.diagnostics) +
        (action ? '<div class="section"><h3>Weighted contributions</h3>' + factors + '</div>' : '') +
        recentMeasurements(t.series);
    } else if (inspectorTab === 'reports') {
      tabContent = '<p class="small">' + safe(r.matcher || 'TF-IDF') + (r.matcher_fallback ? ' · fallback' : '') + ' · ' + r.raw +
        ' raw · ' + r.explicit_links + ' explicit · ' + (r.reviewed_links?.length || 0) + ' confirmed · ' + r.service_groups + ' service groups</p>' +
        banglaBrief(area, action) +
        (r.items.length ? '<details open><summary>Inspect reports and matching evidence</summary>' +
          (r.possible_duplicates.length && !historical ? '<label style="display:grid;gap:4px;margin-top:6px;font-size:0.75rem">Reviewing analyst<input id="review-actor" maxlength="80" placeholder="Name or operator ID"></label>' : '') +
          '<h4 class="report-subhead">Report groups</h4><ul class="list">' +
          Object.entries(r.groups).map(([root, items]) => '<li><code>' + safe(root) + '</code> · ' + items.length +
            (items.length === 1 ? ' report' : ' reports · ' + safe(items.join(', '))) + '</li>').join('') +
          '</ul><h4 class="report-subhead">Original reports</h4>' +
          r.items.map(report => '<div class="rowline"><strong>' + safe(report.text) + '</strong><small>' +
            safe([report.report_id, report.channel, report.issue, report.location_method,
              report.duplicate_of && 'duplicate of ' + report.duplicate_of].filter(Boolean).join(' · ')) + '</small></div>').join('') +
          r.possible_duplicates.map((pair, index) => '<div class="rowline"><p class="small">Possible match · ' +
            safe(pair.matcher || r.matcher || 'TF-IDF') + ' · similarity ' + number(pair.similarity, 3) + '</p>' +
            pair.reports.map(id => { const item = r.items.find(x=>x.report_id === id); return item ? '<blockquote>'+safe(item.text)+'<small>'+safe([id,utc(item.ts),item.landmark || area.name,item.channel].join(' · '))+'</small></blockquote>' : ''; }).join('') +
            (historical ? '' : '<div class="actions">' + ['merge','separate'].map(decision =>
              '<button type="button" class="btn" data-report-review="' + decision + '" data-pair="' + index +
              '" data-dma="' + safe(area.dma_id) + '">' + (decision === 'merge' ? 'Confirm repost' : 'Keep separate') +
              '</button>').join('') + '</div>') + '</div>').join('') + '</details>' : '<p class="small muted">No citizen reports in the 6-hour window.</p>') +
        evidenceReferences(area, action);
    } else {
      tabContent = (work ? '<div><h4>Open work orders</h4><ul class="list">' + work + '</ul></div>' : '') +
        (action ? '<div>' + transitionForm(action.id, action.case, action) +
          '<div style="display:flex;gap:8px;margin-top:8px;flex-wrap:wrap">' + handoffButton(action.id) +
          (action.case ? '<button type="button" class="btn quiet" data-view="cases">Open cases &amp; lab</button>' : '') +
          '</div></div>' : '<p class="small muted">No queued action is open for this DMA in the active snapshot.</p>') +
        evidenceReferences(area, action);
    }

    bodyHtml = '<div class="panel-head"><span class="small muted">Observed ' + (current ? safe(utc(current.ts)) : 'Unavailable') +
      '</span><span class="small muted">' + safe(t.baseline_supplied + ' supplied · ' + t.baseline_generated + ' gen') + '</span></div>' +
      '<div class="seg-tabs" style="margin-top:0" role="tablist" aria-label="Evidence sections">' + tabsHtml + '</div>' +
      '<div class="inspector-tab-body">' + tabContent + '</div>';
  }

  return headerHtml + '<div class="inspector-scroll">' + bodyHtml + '</div>';
}

function drawTrend(series) {
  const canvas = document.querySelector('#night-trend');
  if (!canvas || !series.length) return;
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  if (!width || !height) return;
  const scale = window.devicePixelRatio || 1;
  canvas.width = width * scale;
  canvas.height = height * scale;
  const ctx = canvas.getContext('2d');
  ctx.scale(scale, scale);
  const daily = [...new Map(series.map(row => [row.ts.slice(0,10), row])).values()].slice(-32);
  const left = 30, right = width - 34, top = 11, bottom = height - 18;
  const xFor = index => left + index * (right - left) / Math.max(1, daily.length - 1);
  const levels = [top, (top + bottom) / 2, bottom];
  ctx.strokeStyle = 'rgba(255, 255, 255, 0.08)';
  ctx.lineWidth = 1;
  for (const y of levels) {ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(right,y);ctx.stroke();}
  const firstSupplied = daily.findIndex(row => row.origin !== 'generated');
  if (firstSupplied > 0) {
    ctx.fillStyle = 'rgba(255, 255, 255, 0.04)';
    ctx.fillRect(left, top, xFor(firstSupplied - .5) - left, bottom - top);
  }
  ctx.font = '9.5px Inter, sans-serif';
  for (const [key, color, align] of [['night_flow_kl_h','#22d3ee','left'],['balance_gap','#a3e635','right']]) {
    const values = daily.map(row => row[key]).filter(value => value != null);
    if (!values.length) continue;
    const low = Math.min(...values), high = Math.max(...values);
    const pad = Math.max((high - low) * .12, .25);
    const min = low - pad, max = high + pad;
    let connected = false;
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.beginPath();
    daily.forEach((row,index) => {
      if (row[key] == null) {connected = false;return;}
      const y = bottom - (row[key] - min) * (bottom - top) / (max - min);
      if (connected) ctx.lineTo(xFor(index), y);
      else ctx.moveTo(xFor(index), y);
      connected = true;
    });
    ctx.stroke();
    daily.forEach((row,index) => {
      if (row[key] == null || row.origin === 'generated') return;
      ctx.beginPath();
      ctx.arc(xFor(index), bottom - (row[key] - min) * (bottom - top) / (max-min), 2.5, 0, Math.PI*2);
      ctx.fillStyle = color;ctx.fill();
    });
    ctx.textAlign = align;
    ctx.fillStyle = color;
    levels.forEach((position,i) => ctx.fillText(number(max - (max-min) * i / 2), align === 'left' ? 1 : width - 1, position + 3));
  }
  ctx.fillStyle = '#828b9c';
  ctx.textAlign = 'left';
  ctx.fillText(daily[0].ts.slice(5,10), left, height - 3);
  ctx.textAlign = 'right';
  ctx.fillText(daily.at(-1).ts.slice(5,10), right, height - 3);
}

const transitionLabels = {assign:'Assign', acknowledge:'Acknowledge', act:'Start work', escalate:'Escalate', close:'Close'};
const transitions = {open:['assign','escalate'], assigned:['acknowledge','escalate'], acknowledged:['act','escalate','close'],
  in_progress:['escalate','close'], escalated:['assign','close'], closed:[]};

function transitionForm(id, incident, row) {
  const status = incident?.status || 'open';
  const allowed = transitions[status].filter(action => {
    if (action === 'act' && incident?.work_block) return false;
    if (action === 'assign' && incident?.action === 'acoustic' && !row) return false;
    return action !== 'assign' || !row?.crew_skill || row.action !== 'acoustic' || row.eligible_crews.length;
  });
  const info = incident ? '<p class="small">' + pill(incident.status.replaceAll('_',' '), 'cyan') + ' ' +
    safe('Owner ' + incident.owner + (incident.recipient ? ' · recipient ' + incident.recipient : '')) + '</p>' +
    (incident.work_block ? '<p class="hold-note">' + safe(incident.work_block) + '</p>' : '') : '';
  if (historical || !allowed.length) return info;
  const crewChoices = (row?.eligible_crews || []).map(crew => '<option>' + safe(crew) + '</option>').join('');
  return info + '<form class="form" data-case="' + safe(id) + '"><div class="form-fields"><label>Transition<select name="action">' +
    allowed.map(action => '<option value="' + action + '">' + transitionLabels[action] + '</option>').join('') +
    '</select></label><label>Synthetic operator<input name="actor" required maxlength="80" value="' + safe(incident?.owner || 'Shift coordinator') +
    '"></label></div><label>Reason<input name="reason" required maxlength="300" placeholder="Record the decision for the next shift"></label>' +
    (crewChoices ? '<label data-crew>Crew<select name="crew_id"><option value="">No crew</option>' + crewChoices + '</select></label>' : '') +
    '<div><button class="btn primary">Record transition</button></div></form>';
}

const auditLabels = {
  case_transition:'Case transition', work_order_update:'Work order updated', report_review:'Report review',
  replay:'Scenario replay', csv_ingest:'CSV import', invalid_ingest:'Ingest validation', component_status:'Component status',
};

function caseEvent(event) {
  return ['case_transition','work_order_update','report_review'].includes(event.kind);
}

function timelineEvent(event) {
  const context = [event.scenario ? 'Replay ' + event.scenario : null, event.wo_id, event.actor,
    event.component, event.crew_id, event.source, event.decision, event.reports?.join(' / ')].filter(Boolean);
  const ev = event.evidence ? '<details><summary>Evidence at decision time</summary><p class="small">' +
    safe(event.evidence.reason) + '</p><p class="small muted">Rank ' + safe(event.evidence.rank) + ' · ' +
    number(event.evidence.score, 2) + ' points · gap ' + number(event.evidence.balance_gap) + ' kL/d · night flow ' +
    number(event.evidence.night_flow) + ' kL/h · observed ' + safe(utc(event.evidence.metric_observed_at)) +
    '</p></details>' : '';
  const totals = event.accepted != null ?
    '<p class="small muted">' + event.accepted + ' accepted · ' + (event.rejected || 0) + ' rejected</p>' : '';
  return '<li class="timeline-event' + (caseEvent(event) ? ' case-event' : '') + '"><div class="timeline-head"><strong>' +
    safe(auditLabels[event.kind] || event.kind.replaceAll('_', ' ')) + '</strong><time datetime="' + safe(event.at) +
    '">' + safe(utc(event.at)) + '</time></div>' +
    (event.to ? '<div class="timeline-state">' + pill(event.from, 'neutral') + '<span aria-hidden="true">→</span>' +
      pill(event.to, 'cyan') + '</div>' : '') +
    (context.length ? '<p class="timeline-context">' + safe(context.join(' · ')) + '</p>' : '') +
    (event.reason || event.notes ? '<p class="small">' + safe(event.reason || event.notes) + '</p>' : '') +
    (event.resolution ? '<p class="small muted">Resolution · ' + safe(event.resolution.replaceAll('_',' ')) + '</p>' : '') +
    (event.assignee_role ? '<p class="small muted">Assignee role · ' + safe(event.assignee_role) + '</p>' : '') +
    totals + ev +
    (event.evidence_snapshot ? '<button type="button" class="text-button snapshot-link" data-command="snapshot:' +
      safe(event.evidence_snapshot) + '">Open recorded snapshot</button>' : '') + '</li>';
}

function handoffButton(id) {
  return '<button class="btn primary" type="button" data-review-tool="handoff" data-key="' + safe(id) + '">Bilingual handoff</button>';
}

function ablationHtml() {
  if (!cachedAblation) {
    request('/api/benchmarks/roles').then(data => {
      cachedAblation = data;
      if (view === 'cases' && labTab === 'ablation') renderOperationsStudio();
    }).catch(e => notice(e.message));
    return '<p class="small muted" style="padding:10px 0">Loading multi-role ablation experiments…</p>';
  }
  const keys = Object.keys(cachedAblation);
  const currentKey = cachedAblation[ablationFixture] ? ablationFixture : keys[0];
  const run = cachedAblation[currentKey];
  const switcher = '<div class="seg-tabs" style="margin-top:8px">' + keys.map(k =>
    '<button type="button" class="seg-tab' + (k === currentKey ? ' active' : '') + '" data-ablation-fixture="' + safe(k) + '">' + safe(k) + '</button>'
  ).join('') + '</div>';
  const rows = Object.entries(run.variants).map(([role, r]) =>
    '<tr><td><strong>' + safe(role) + '</strong></td><td>' + safe(r.rank_changes) +
    '</td><td class="mono">' + safe((r.top_five || []).join(' → ') || 'None') + '</td></tr>'
  ).join('');
  return '<div class="lab-callout"><strong>Why Role Ablation?</strong> Proves each evidence source (Temporal, Pressure, Citizen reports, Impact) and SLA fallback meaningfully shifts priority rankings and isolates degraded telemetry safely.</div>' +
    switcher + '<p class="small muted" style="margin:7px 0 4px">Baseline full order: <span class="mono">' + safe((run.full || []).join(' → ')) + '</span></p>' +
    '<div class="table-scroll"><table class="history-table"><thead><tr><th>Withheld Role / Mode</th><th>Moved</th><th>Top 5 Queue Order</th></tr></thead><tbody>' +
    rows + '</tbody></table></div>';
}

function benchmarkHtml() {
  if (!cachedBenchmark) {
    request('/api/benchmarks/scenario-b').then(data => {
      cachedBenchmark = data;
      if (view === 'cases' && labTab === 'benchmark') renderOperationsStudio();
    }).catch(e => notice(e.message));
    return '<p class="small muted" style="padding:10px 0">Loading Scenario B masked-link benchmark…</p>';
  }
  const rows = Object.entries(cachedBenchmark.summary).map(([k, m]) =>
    '<tr><th>' + safe(k.toUpperCase()) + '</th><td>' + m.direct_found + '/' + m.direct_total + '</td><td>' +
    m.transitive_found + '/' + m.transitive_total + '</td><td>' + m.unannotated_candidates + '</td><td>' + m.candidates + '</td></tr>'
  ).join('');
  const cross = cachedBenchmark.pairs.find(p => p.pair.includes('RPT-B-0001') && p.pair.includes('RPT-B-0003'));
  return '<div class="lab-callout"><strong>CPU ONNX v4 vs TF-IDF:</strong> Offline benchmark on 10 burst citizen complaints with explicit links withheld during scoring.</div>' +
    '<div class="table-scroll"><table class="history-table"><thead><tr><th>Matcher</th><th>Direct</th><th>Transitive</th><th>Unannotated</th><th>Suggested</th></tr></thead><tbody>' +
    rows + '</tbody></table></div>' +
    (cross ? '<p class="small" style="margin-top:8px">Bangla–English cross-script pair <code class="mono">' +
      safe(cross.pair.join(' / ')) + '</code> · TF-IDF <strong>' + number(cross.tfidf, 3) + '</strong> vs ONNX v4 <strong class="accent-text">' +
      number(cross.onnx, 3) + '</strong></p>' : '');
}

function renderOperationsStudio() {
  const cases = Object.values(snapshot.cases);
  const caseRows = cases.map(incident => '<div class="rowline"><h3>' + safe(incident.title + ' · ' + incident.name) + '</h3>' +
    '<p class="small muted" style="margin-bottom:6px">' + safe(incident.work_block || incident.next_step) + '</p>' +
    handoffButton(incident.id) + transitionForm(incident.id, incident,
      snapshot.entries.find(row => row.id === incident.id)) + '</div>').join('');
  const quickLaunch = !cases.length ? '<div class="case-quick-pills">' +
    snapshot.entries.slice(0, 3).map(row => '<button type="button" class="btn quiet" data-select="' + safe(row.id) +
      '">Inspect #' + row.rank + ' · ' + safe(row.name) + '</button>').join('') + '</div>' : '';

  const audit = [...snapshot.audit].reverse().filter(event =>
    auditFilter === 'all' || (auditFilter === 'cases' ? caseEvent(event) : !caseEvent(event))).map(timelineEvent).join('');
  const auditFilters = [['all','All events'],['cases','Case and analyst'],['system','Replays and system']].map(([key, label]) =>
    '<button type="button" class="btn quiet" data-audit-filter="' + key + '" aria-pressed="' +
    (auditFilter === key) + '">' + label + '</button>').join('');

  const scenarioTiles = scenarios.map(([id, title, detail]) => {
    const active = id === 'B+C'
      ? (snapshot.replays.includes('B') && snapshot.replays.includes('C'))
      : (id === 'E:closure' ? lastCommand === 'E:closure' : snapshot.replays.includes(id));
    return '<button type="button" class="scenario-tile' + (active ? ' active' : '') + '" data-command="' + safe(id) + '">' +
      '<strong>Replay ' + safe(id + ' · ' + title) + '</strong><small>' + safe(detail) + '</small></button>';
  }).join('');

  const changes = snapshot.changes.slice(0, 10).map(change => '<div class="change"><strong>' +
    safe(change.name + ' · ' + change.action) + '</strong><p>' + safe(change.before ? 'Rank ' + change.before : 'New action') +
    ' → ' + safe(change.after ? 'rank ' + change.after : 'removed') + ' · ' + safe(change.reason) + '</p></div>').join('');

  const rejectsTable = snapshot.rejects.length ?
    '<div class="section"><h3>Rejected input rows (' + snapshot.rejects.length + ')</h3><div class="table-scroll"><table class="history-table">' +
    '<thead><tr><th>CSV Line</th><th>Validation Error</th><th>Column</th></tr></thead><tbody>' +
    snapshot.rejects.map(row => '<tr><td class="mono">' + safe(row.row) + '</td><td>' + pill(row.code, 'warn') +
      '</td><td class="mono">' + safe(row.field) + '</td></tr>').join('') +
    '</tbody></table></div></div>' : '';

  const ingestTabHtml = '<div class="actions" style="margin-top:8px">' + control('invalid', 'Run invalid ingest', 'primary') + '</div>' +
    rejectsTable +
    '<div class="section"><h3>Import CSV observations or reports</h3><form class="form" id="csv-import">' +
    '<div class="form-fields"><label>Source<select name="source"><option value="dma_metrics">DMA meters</option><option value="citizen_reports">' +
    'Citizen reports</option><option value="pressure_events">Pressure events</option></select></label>' +
    '<label>CSV file<input name="file" type="file" accept=".csv,text/csv" required></label></div>' +
    '<div><button class="btn primary">Validate and import</button></div></form></div>';

  const labBody = labTab === 'ingest' ? ingestTabHtml : (labTab === 'ablation' ? ablationHtml() : benchmarkHtml());

  const leftCol = '<div class="ops-col">' +
    '<section class="panel"><div class="panel-head"><h2>Human-owned cases</h2>' +
    pill(cases.length + ' active', cases.length ? 'cyan' : 'neutral') + '</div>' +
    (caseRows || '<p class="small muted" style="margin-top:8px">Open an action in Shift Priorities to record the first case transition.</p>' + quickLaunch) +
    '</section>' +
    '<section class="panel"><div class="panel-head"><h2>Audit timeline &amp; snapshots</h2>' +
    '<a class="btn" href="/api/audit?download=true&amp;snapshot_id=' + encodeURIComponent(snapshot.snapshot_id) +
    '">Export JSON</a></div><div class="actions audit-filters" aria-label="Filter audit events">' + auditFilters +
    '</div>' + (audit ? '<ol class="timeline">' + audit + '</ol>' : '<p class="small muted">No matching events in this snapshot.</p>') +
    '<details><summary>Decision snapshots (' + revisionList.length + ')</summary><div class="queue-list" style="margin-top:8px">' +
    revisionList.slice(0,20).map(item => control('snapshot:' + item.snapshot_id, item.snapshot_id +
      (item.snapshot_id === snapshot.snapshot_id ? ' · viewing' : '') + ' · ' + utc(item.published_at), 'quiet')).join('') +
    '</div></details></section></div>';

  const rightCol = '<div class="ops-col">' +
    '<section class="panel"><div class="panel-head"><div><h2>Scenario replays &amp; component resilience</h2>' +
    '<p class="small muted">Applied: ' + safe(snapshot.replays.join(' · ') || 'opening shift') + '</p></div>' +
    '<button type="button" class="btn quiet" data-review-tool="compare">Compare snapshots</button></div>' +
    '<div class="scenario-grid">' + scenarioTiles + '</div>' +
    '<div class="resilience-box"><span class="small muted">Component degradation:</span><div class="actions">' +
    control('citizen', 'Disable report role') + control('matcher', 'Disable ONNX') +
    control('ranker', 'Disable ranker') + control('restore', 'Restore components', 'primary') +
    '</div></div>' +
    '<div class="section"><h3>Latest decision changes</h3>' +
    (changes || '<p class="small muted">No ranking changes in this snapshot.</p>') + '</div></section>' +
    '<section class="panel"><div class="panel-head"><h2>Validation, role ablation &amp; CSV schema lab</h2>' +
    '<span class="small muted">Inline model diagnostics</span></div>' +
    '<div class="seg-tabs" role="tablist" aria-label="Lab validation tools">' +
    '<button type="button" class="seg-tab' + (labTab === 'ingest' ? ' active' : '') + '" data-lab-tab="ingest">CSV Ingest &amp; Schema</button>' +
    '<button type="button" class="seg-tab' + (labTab === 'ablation' ? ' active' : '') + '" data-lab-tab="ablation">Role Ablation</button>' +
    '<button type="button" class="seg-tab' + (labTab === 'benchmark' ? ' active' : '') + '" data-lab-tab="benchmark">ONNX Benchmark</button>' +
    '</div>' + labBody + '</section></div>';

  workspace.innerHTML = '<div class="ops-studio">' + leftCol + rightCol + '</div>';
  if (historical) workspace.querySelectorAll('button,input,select').forEach(ctrl => {ctrl.disabled = true;});
}

document.addEventListener('click', async event => {
  const button = event.target.closest('button');
  if (!button || busy) return;

  if (button.dataset.queueTab) {
    const tab = button.dataset.queueTab;
    const tabTitles = {acoustic:'Acoustic survey', callback:'Service callback'};
    if (tab === 'all') Object.assign(queueFilters, {action:'', actionTitle:'', confidence:''});
    else if (tab === 'review') Object.assign(queueFilters, {action:'', actionTitle:'', confidence:'review'});
    else Object.assign(queueFilters, {action:tab, actionTitle:tabTitles[tab] || tab, confidence:''});
    renderQueue();
    return;
  }
  if (button.dataset.rightPane) {
    rightPane = button.dataset.rightPane;
    renderQueue();
    return;
  }
  if (button.dataset.inspectorTab) {
    inspectorTab = button.dataset.inspectorTab;
    rightPane = 'dispatch';
    render();
    return;
  }
  if (button.dataset.labTab) {
    labTab = button.dataset.labTab;
    renderOperationsStudio();
    return;
  }
  if (button.dataset.ablationFixture) {
    ablationFixture = button.dataset.ablationFixture;
    renderOperationsStudio();
    return;
  }
  if (button.dataset.heroMode) {
    heroMode = button.dataset.heroMode;
    render();
    return;
  }
  if (button.dataset.dockTab) {
    dockTab = button.dataset.dockTab;
    renderQueue();
    return;
  }
  if (button.hasAttribute('data-clear-queue')) {
    Object.assign(queueFilters, {query:'', action:'', actionTitle:'', confidence:''});
    const gs = document.querySelector('#global-search');
    if (gs) gs.value = '';
    renderQueue();
    return;
  }
  if (button.dataset.view) {
    view = button.dataset.view === 'cases' || button.dataset.view === 'replay' ? 'cases' : 'queue';
    if (view === 'cases') {
      try { revisionList = await request('/api/snapshots'); }
      catch (error) { notice(error.message); }
    }
    render();
    return;
  }
  if (button.dataset.select) {
    selected = button.dataset.select;
    if (view !== 'queue') {
      view = 'queue';
      render();
    } else {
      renderQueue();
    }
    return;
  }
  if (button.dataset.map) {
    const dmaId = button.dataset.map;
    const match = snapshot.entries.find(row => row.dma_id === dmaId);
    selected = match ? match.id : 'area:' + dmaId;
    renderQueue();
    return;
  }
  if (button.dataset.mapAction) {
    const act = button.dataset.mapAction;
    if (act === 'in') mapState.zoom = Math.min(16, mapState.zoom + 0.6);
    else if (act === 'out') mapState.zoom = Math.max(10.5, mapState.zoom - 0.6);
    else if (act === 'reset') {
      const c = document.querySelector('#dma-map');
      resetMapViewport(c?.clientWidth || 520, c?.clientHeight || 490);
    }
    else if (act === 'osm') mapState.osm = !mapState.osm;
    renderQueue();
    return;
  }
  if (button.dataset.auditFilter) {
    auditFilter = button.dataset.auditFilter;
    renderOperationsStudio();
    workspace.querySelector('[data-audit-filter][aria-pressed="true"]')?.focus();
    return;
  }
  if (button.dataset.reportReview && !historical) {
    const dma = button.dataset.dma;
    const pair = snapshot.areas.find(area => area.dma_id === dma).reports.possible_duplicates[button.dataset.pair];
    const actor = workspace.querySelector('#review-actor')?.value.trim();
    if (!actor) { notice('Enter the reviewing analyst name or ID.'); workspace.querySelector('#review-actor')?.focus(); return; }
    await update('/api/reports/' + encodeURIComponent(dma) + '/reviews', {
      reports: pair.reports, decision: button.dataset.reportReview,
      actor, snapshot_id: snapshot.snapshot_id
    });
    return;
  }
  const command = button.dataset.command;
  if (!command) return;
  if (command === 'latest' || command.startsWith('snapshot:')) {
    const key = command === 'latest' ? null : command.slice(9);
    try {
      snapshot = await request('/api/queue' + (key ? '?snapshot_id=' + encodeURIComponent(key) : ''));
      historical = Boolean(key);
      selected = null;
      lastCommand = '';
      notice('');
      render();
    } catch (error) { notice(error.message); }
    return;
  }
  if (historical) return;
  if (command === 'reset') {selected = null; demoCrewTags = {}; update('/api/reset', {}, command);}
  else if (command === 'invalid') {labTab = 'ingest'; update('/api/invalid-ingest', {});}
  else if (['citizen','ranker','matcher','restore'].includes(command)) update('/api/outage', {component: command === 'restore' ? null : command});
  else if (scenarios.some(([id]) => id === command)) update('/api/replays',
    {scenarios: command === 'E:closure' ? ['E'] : command.split('+'), closure_only: command === 'E:closure'}, command);
});

document.addEventListener('input', event => {
  if (event.target.id !== 'global-search') return;
  queueFilters.query = event.target.value;
  if (snapshot) {
    if (view !== 'queue') {
      view = 'queue';
      render();
      const s = document.querySelector('#global-search');
      if (s) s.focus();
    } else {
      renderQueueCards(snapshot.entries);
    }
  }
});

workspace.addEventListener('change', event => {
  if (event.target.id === 'queue-action') {
    queueFilters.action = event.target.value;
    queueFilters.actionTitle = event.target.selectedOptions[0]?.textContent || '';
  } else if (event.target.id === 'queue-confidence') {
    queueFilters.confidence = event.target.value;
  } else {
    return;
  }
  renderQueue();
});

workspace.addEventListener('submit', async event => {
  if (event.target.id === 'csv-import') {
    event.preventDefault();
    if (historical || busy) return;
    const form = new FormData(event.target);
    const file = form.get('file');
    if (!file.size || file.size > 262144) {
      notice('Choose a nonempty CSV file up to 256 KiB.');
      return;
    }
    try {
      await update('/api/ingest', {source: form.get('source'), contents: await file.text()});
    } catch (error) { notice(error.message); }
    return;
  }
  const form = event.target.closest('[data-case]');
  if (!form) return;
  event.preventDefault();
  const body = Object.fromEntries(new FormData(form));
  body.crew_id = body.action === 'assign' ? (body.crew_id || null) : null;
  body.request_id = crypto.randomUUID();
  body.snapshot_id = snapshot.snapshot_id;
  update('/api/cases/' + encodeURIComponent(form.dataset.case) + '/transitions', body);
});

window.addEventListener('resize', () => {
  if (!snapshot) return;
  const {area} = activeSelection(snapshot.entries);
  if (view === 'queue') {
    drawMap(area);
    if (rightPane === 'overview' && heroMode === 'trend') drawTrend(area.temporal.series);
  }
});

request('/api/queue').then(data => {snapshot = data; render();}).catch(error => {
  workspace.setAttribute('aria-busy','false');
  notice(error.message);
});

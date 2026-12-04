let snapshot;
let view = 'queue';
let selected;
let busy = false;
let historical = false;
let revisionList = [];
let auditFilter = 'all';
let lastCommand = '';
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
const titles = {queue:'Shift priorities', map:'DMA map', cases:'Cases and audit', replay:'Scenario replay lab'};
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

function render() {
  document.querySelectorAll('[data-view]').forEach(button => {
    if (button.dataset.view === view) button.setAttribute('aria-current','page');
    else button.removeAttribute('aria-current');
  });
  const status = document.querySelector('#live-status');
  const degraded = snapshot.ingest_status !== 'ok' || snapshot.unavailable_roles?.length;
  status.textContent = historical ? 'Historical snapshot' : degraded ? 'Degraded operation' : 'Desk online';
  status.classList.toggle('warn', Boolean(degraded));
  document.querySelector('#version').textContent = 'Policy ' + snapshot.policy_version + ' · Snapshot ' + snapshot.snapshot_id;
  const verification = snapshot.entries.filter(row => row.review_required).length;
  const roles = snapshot.unavailable_roles || [];
  document.querySelector('#overview').innerHTML =
    '<section class="intro"><div><p class="eyebrow">Water loss &amp; leak prioritization</p><h1>' + titles[view] +
    '</h1></div>' + control('latest', historical ? 'Return to current shift' : 'Refresh') + '</section>' +
    (historical ? '<div class="next"><strong>Historical snapshot · read only</strong><p>' +
      safe(snapshot.snapshot_id) + '</p></div>' : '') +
    '<div class="stats"><div class="stat"><span>Replay clock</span><strong>' +
    safe(times.format(new Date(snapshot.as_of))) + '</strong><small>Dhaka · ' + safe(utc(snapshot.as_of)) + '</small></div>' +
    '<div class="stat"><span>Ingest status</span><strong>' + safe(snapshot.ingest_status === 'ok' ? 'Healthy' : snapshot.ingest_status) +
    '</strong><small>' + safe(roles.length ? 'Unavailable: ' + roles.map(role => role === 'citizen' ? 'reports' : role).join(', ') :
      'Four evidence roles online') + '</small></div>' +
    '<div class="stat"><span>Acoustic crews available</span><strong>' + snapshot.available_acoustic_crews.length +
    '</strong><small>' + safe(snapshot.available_acoustic_crews.join(', ') || 'No free acoustic crew') + '</small></div>' +
    '<div class="stat"><span>Ranked actions</span><strong>' + snapshot.entries.length +
    '</strong><small>' + verification + ' require review</small></div></div>';
  renderToolbar();
  workspace.setAttribute('aria-busy', 'false');
  if (view === 'queue') renderQueue();
  else if (view === 'map') renderMap();
  else if (view === 'cases') renderCases();
  else renderReplay();
}

function renderToolbar() {
  document.querySelector('#replay-toolbar').innerHTML =
    '<section class="toolbar" aria-label="Scenario replay controls"><fieldset class="toolbar-controls"' +
    (historical ? ' disabled' : '') + '><legend>Scenario replays</legend><div class="toolbar-actions">' +
    scenarios.map(([id, title]) => control(id, 'Replay ' + id + ' · ' + title,
      ['B', 'C', 'B+C'].includes(id) ? 'primary' : '')).join('') +
    control('reset','Reset demo','quiet') + '</div></fieldset></section>';
  const count = snapshot.changes.length;
  const isScenario = scenarios.some(([id]) => id === lastCommand);
  document.querySelector('#replay-notice').innerHTML = isScenario && !historical ?
    '<div class="replay-result">' + pill('Replay ' + lastCommand) +
    '<span>' + (count ? count + ' ranked action' + (count === 1 ? '' : 's') + ' with changes' : 'No ranking changes') +
    '</span><button type="button" class="text-button" data-view="replay">View replay results</button></div>' : '';
}

function byDma(dma) {
  return snapshot.areas.find(area => area.dma_id === dma);
}

function confidencePill(row) {
  return pill(row.review_required ? row.confidence + ' · review' : row.confidence,
    row.review_required || row.confidence === 'low' ? 'warn' : 'neutral');
}

function crewComparison(entries) {
  const candidates = [...new Map(entries.filter(row => row.action === 'acoustic').map(row => [row.dma_id, row])).values()].slice(0, 2);
  const next = candidates.find(row => row.eligible_crews.length) ||
    entries.find(row => row.action === 'acoustic' && row.eligible_crews.length);
  const cards = candidates.map(row => {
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
      '<dl class="crew-factors" aria-label="Weighted ranking contributions">' +
      Object.entries({evidence:'Evidence',impact:'Impact',sla:'SLA',age:'Age'}).map(([key, label]) =>
        '<div><dt>' + label + '</dt><dd>' + number(row.contributions[key], 2) + '</dd></div>').join('') + '</dl>' +
      '<div class="crew-card-foot"><span class="' + (row.eligible_crews.length ? 'accent-text' : 'muted') + '">' +
      safe(row.eligible_crews.join(', ') || (row.review_required ? 'Verification before assignment' : 'No eligible crew')) +
      '</span><button type="button" class="text-button" data-select="' + safe(row.id) +
      '">Inspect<span class="sr-only"> ' + safe(row.name) + '</span></button></div></article>';
  }).join('');
  return '<section class="panel crew-comparison" aria-labelledby="crew-comparison-title"><div class="panel-head">' +
    '<div><h2 id="crew-comparison-title">Acoustic crew comparison</h2><p class="muted small">' +
    (next ? 'Next eligible assignment <strong>' + safe(next.name + ' · ' + next.eligible_crews.join(', ')) + '</strong>' :
      'No acoustic assignment is currently eligible.') + '</p></div><button class="btn" data-review-tool="compare">What changed?</button></div>' +
    (cards ? '<div class="crew-grid">' + cards + '</div>' : '<p class="muted">No acoustic candidates in this snapshot.</p>') +
    '</section>';
}

function queueControls(entries) {
  const options = new Map(entries.map(row => [row.action, row.title]));
  if (queueFilters.action && !options.has(queueFilters.action)) options.set(queueFilters.action, queueFilters.actionTitle);
  const option = (value, label, selection) => '<option value="' + safe(value) + '"' +
    (value === selection ? ' selected' : '') + '>' + safe(label) + '</option>';
  return '<div class="queue-filters" role="group" aria-label="Filter action queue">' +
    '<label>Search queue<input id="queue-search" type="search" placeholder="DMA name or ID" value="' + safe(queueFilters.query) + '"></label>' +
    '<label>Action type<select id="queue-action">' + option('', 'All actions', queueFilters.action) +
    [...options].sort((a, b) => a[1].localeCompare(b[1])).map(([key, label]) => option(key, label, queueFilters.action)).join('') +
    '</select></label><label>Confidence or review<select id="queue-confidence">' +
    [['','Any confidence'],['high','High'],['medium','Medium'],['low','Low'],['review','Review required']]
      .map(([key,label]) => option(key, label, queueFilters.confidence)).join('') +
    '</select></label></div><div class="queue-count"><p id="queue-count" role="status"></p>' +
    '<button type="button" class="text-button" data-clear-queue>Clear filters</button></div><div id="queue-results" class="queue"></div>';
}

function renderQueueResults(entries) {
  const query = queueFilters.query.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const filtered = entries.filter(row => {
    const text = (row.name + ' ' + row.dma_id).toLowerCase();
    return query.every(word => text.includes(word)) &&
      (!queueFilters.action || row.action === queueFilters.action) &&
      (!queueFilters.confidence || (queueFilters.confidence === 'review' ? row.review_required : row.confidence === queueFilters.confidence));
  });
  document.querySelector('#queue-count').textContent = filtered.length + ' of ' + entries.length + ' actions';
  document.querySelector('[data-clear-queue]').hidden = !(query.length || queueFilters.action || queueFilters.confidence);
  document.querySelector('#queue-results').innerHTML = filtered.map(row => {
    const area = byDma(row.dma_id);
    const t = area.temporal;
    const linked = area.work_orders.find(order => order.wo_id === row.wo_id);
    return '<button type="button" class="queue-row ' + (row.id === selected ? 'selected' : '') +
      '" data-select="' + safe(row.id) + '" aria-pressed="' + (row.id === selected) + '"><span class="rank">' +
      row.rank + '</span><span class="main-text"><strong>' + safe(row.title) + '</strong><small>' + safe(row.name) +
      '</small>' + (row.case?.owner || linked ? '<small>' + safe(row.case?.owner || linked.assignee_role || linked.wo_id) +
        (row.sla_hours == null ? '' : ' · SLA ' + number(row.sla_hours, 0) + 'h') + '</small>' : '') +
      '</span><span class="queue-measure"><small>Balance gap / night flow</small><strong>' +
      number(t.gap) + ' <span>kL/d</span> / ' + number(t.latest?.night_flow_kl_h) + ' <span>kL/h</span></strong></span>' +
      '<span class="queue-status">' + confidencePill(row) + '<small>' + safe('Pressure ' + area.pressure.status) +
      '</small></span><span class="score">' + (row.fallback ? '—' : number(row.score, 2)) + '</span></button>';
  }).join('') || '<p class="muted">' + (entries.length ? 'No actions match these filters.' : 'No ranked actions.') + '</p>';
}

function operationsPanels() {
  const roleNames = {temporal:'Temporal / NRW', pressure:'Pressure evidence', citizen:'Citizen reports',
    impact:'Impact and crews', ranker:'Priority ranker'};
  const roster = snapshot.crew_capacity || [];
  const availability = {available:'Available', off_shift:'Off shift', roster_busy:'Rostered busy',
    assigned:'Assigned', capacity_reached:'Capacity reached'};
  const skillNames = {acoustic_survey:'Acoustic survey', excavation_repair:'Excavation and repair',
    pressure_survey:'Pressure survey', meter_audit:'Meter audit'};
  const roles = Object.entries(roleNames).map(([key, name]) => {
    const working = snapshot.role_health?.[key] ?? !(snapshot.unavailable_roles || []).includes(key);
    return '<li><span>' + safe(name) + '</span>' +
      pill(working ? 'Available' : (key === 'ranker' ? 'Fallback active' : 'Unavailable'), working ? 'neutral' : 'warn') + '</li>';
  }).join('');
  const rosterItems = roster.map(crew => '<li><div class="panel-head"><strong>' + safe(crew.crew_name) + '</strong>' +
    pill(availability[crew.availability] || crew.availability, crew.availability === 'available' ? '' : 'neutral') +
    '</div><p class="small muted">' + safe(crew.crew_id + ' · ' + (skillNames[crew.crew_type] || crew.crew_type)) +
    '</p><div class="crew-load"><span>' + crew.jobs_used + '/' + crew.capacity + ' jobs booked</span><meter min="0" max="' +
    crew.capacity + '" value="' + crew.jobs_used + '" aria-label="Shift jobs booked for ' + safe(crew.crew_name) + '">' +
    crew.jobs_used + ' of ' + crew.capacity + '</meter></div>' +
    '<small class="muted">' + safe(utc(crew.shift_start) + ' to ' + utc(crew.shift_end)) + '</small>' +
    (crew.active_case_id ? '<small class="active-crew-case">Active case <code>' + safe(crew.active_case_id) + '</code></small>' : '') +
    '</li>').join('');
  const offline = snapshot.areas.filter(area => area.pressure.status === 'offline').length;
  const stale = snapshot.areas.filter(area => area.pressure.status === 'stale').length;
  return '<div class="operations-grid"><section class="panel" aria-labelledby="crew-capacity-title">' +
    '<h2 id="crew-capacity-title">Crew capacity</h2>' +
    (rosterItems ? '<ul class="roster-list">' + rosterItems + '</ul>' :
      '<p class="small muted">Roster capacity is unavailable in this snapshot.</p>') +
    '</section><section class="panel" aria-labelledby="role-health-title"><h2 id="role-health-title">Role health</h2>' +
    '<ul class="role-list">' + roles + '</ul><div class="section"><h3>Pressure feeds</h3>' +
    '<p class="small muted">' + stale + ' stale · ' + offline + ' offline</p></div></section></div>';
}

function renderQueue() {
  const entries = snapshot.entries;
  const current = entries.find(row => row.id === selected);
  const chosen = current || (!snapshot.areas.some(area => 'area:' + area.dma_id === selected) ? entries[0] : null);
  if (chosen) selected = chosen.id;
  const area = snapshot.areas.find(item => item.dma_id === chosen?.dma_id || 'area:' + item.dma_id === selected);
  const areas = snapshot.areas.map(item => '<button class="area-row ' + (selected === 'area:' + item.dma_id ? 'selected' : '') +
    '" data-select="area:' + safe(item.dma_id) + '"><span class="main-text"><strong>' + safe(item.name) +
    '</strong><small>' + safe(item.dma_id) + '</small></span>' + pressurePill(item.pressure.status) + '</button>').join('');
  workspace.innerHTML = '<div class="grid command-grid"><div class="queue-column">' + crewComparison(entries) +
    '<section class="panel"><div class="panel-head"><h2>Action queue</h2>' +
    pill(snapshot.outage === 'ranker' ? 'Fallback order' : 'Priority order', snapshot.unavailable_roles?.length ? 'warn' : 'neutral') +
    '</div>' + queueControls(entries) +
    '<details><summary>All eight DMA records</summary><div class="queue">' + areas +
    '</div></details>' + (snapshot.unresolved_reports.length ? '<details><summary>Reports awaiting location review (' +
    snapshot.unresolved_reports.length + ')</summary>' + snapshot.unresolved_reports.map(report =>
      '<div class="rowline"><strong>' + safe(report.text) + '</strong><small>' +
      safe(report.review_reason) + '</small></div>').join('') + '</details>' : '') +
    '</section>' + operationsPanels() + '</div><section class="panel evidence-panel" id="evidence" aria-label="Evidence drawer" tabindex="-1">' +
    (area ? evidence(area, chosen) : '<p>Select a DMA to open its evidence.</p>') + '</section></div>';
  renderQueueResults(entries);
  if (area) drawTrend(area.temporal.series);
}

function pressurePill(status) {
  return pill('Pressure ' + status, status === 'stale' || status === 'offline' ? 'warn' : 'neutral');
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
function resetMapViewport(width = 520, height = 390) {
  const areas = snapshot.areas;
  const lons = areas.map(a => a.centroid_lon);
  const lats = areas.map(a => a.centroid_lat);
  const minLon = Math.min(...lons), maxLon = Math.max(...lons);
  const minLat = Math.min(...lats), maxLat = Math.max(...lats);
  mapState.centerLon = (minLon + maxLon) / 2;
  mapState.centerLat = (minLat + maxLat) / 2;
  const dx = Math.max(1e-6, mercX(maxLon, 0) - mercX(minLon, 0));
  const dy = Math.max(1e-6, mercY(minLat, 0) - mercY(maxLat, 0));
  const zx = Math.log2((width - 90) / dx);
  const zy = Math.log2((height - 90) / dy);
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
        if (view === 'map' && snapshot) {
          const area = snapshot.areas.find(item => selected === 'area:' + item.dma_id) || snapshot.areas[0];
          drawMap(area);
        }
      } else {
        entry.status = 'empty';
      }
    })
    .catch(() => { entry.status = 'empty'; });
  return entry;
}

function renderMap() {
  const area = snapshot.areas.find(item => selected === 'area:' + item.dma_id) || snapshot.areas[0];
  const best = snapshot.entries.find(row => row.dma_id === area.dma_id);
  if (mapState.centerLon === null) resetMapViewport();
  workspace.innerHTML = '<div class="grid map-grid"><section class="panel"><h2>Dhaka DMA map</h2>' +
    '<p class="small muted">Interactive Web Mercator map · two supplied boundaries · six centroid-only areas</p>' +
    '<div class="map-controls"><div class="map-controls-group">' +
    '<button type="button" class="btn" data-map-action="in" aria-label="Zoom in">+</button>' +
    '<button type="button" class="btn" data-map-action="out" aria-label="Zoom out">−</button>' +
    '<button type="button" class="btn quiet" data-map-action="reset">Reset view</button></div>' +
    '<button type="button" class="btn" data-map-action="osm" aria-pressed="' + mapState.osm + '">OpenStreetMap Dhaka</button></div>' +
    '<div class="map-viewport"><canvas id="dma-map" aria-label="Interactive Dhaka DMA boundaries, OpenStreetMap basemap and critical sites"></canvas>' +
    '<div id="map-markers"></div></div><div class="map-key small"><span>▧ Supplied boundary</span>' +
    '<span>● DMA center</span><span>✛ Critical site</span>' +
    '<span id="map-attribution">' + (mapState.osm && mapState.hasTiles ? '© OpenStreetMap contributors' : 'Offline schematic grid') + '</span></div>' +
    '<ul class="map-list">' + snapshot.areas.map(item => '<li><button class="area-row ' +
      (area.dma_id === item.dma_id ? 'selected' : '') + '" data-map="' + safe(item.dma_id) +
      '"><span class="main-text"><strong>' + safe(item.name) + '</strong><small>' + safe(item.dma_id) +
      '</small></span>' + pressurePill(item.pressure.status) + '</button></li>').join('') +
    '</ul></section><section class="panel" id="evidence">' + evidence(area, best) + '</section></div>';
  const canvas = document.querySelector('#dma-map');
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
  drawMap(area);
  drawTrend(area.temporal.series);
}

function drawMap(active) {
  const canvas = document.querySelector('#dma-map');
  const markers = document.querySelector('#map-markers');
  if (!canvas || !markers) return;
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  const scale = window.devicePixelRatio || 1;
  canvas.width = width * scale;
  canvas.height = height * scale;
  const ctx = canvas.getContext('2d');
  ctx.scale(scale, scale);
  const areas = snapshot.areas;
  const cx = mercX(mapState.centerLon, mapState.zoom);
  const cy = mercY(mapState.centerLat, mapState.zoom);
  const point = (lon, lat) => [width / 2 + mercX(lon, mapState.zoom) - cx, height / 2 + mercY(lat, mapState.zoom) - cy];

  ctx.fillStyle = '#101923';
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
    if (drewOsm) {
      ctx.fillStyle = 'rgba(11, 18, 27, 0.36)';
      ctx.fillRect(0, 0, width, height);
    }
  }
  const attr = document.querySelector('#map-attribution');
  if (attr) attr.textContent = drewOsm ? '© OpenStreetMap contributors' : 'Offline schematic grid';

  if (!drewOsm) {
    ctx.strokeStyle = '#283b4a';
    ctx.lineWidth = 1;
    for (let x = width / 2 % 38; x < width; x += 38) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, height); ctx.stroke();
    }
    for (let y = height / 2 % 38; y < height; y += 38) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(width, y); ctx.stroke();
    }
  }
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
      ctx.fillStyle = drewOsm ? 'rgba(44, 186, 155, 0.25)' : '#79c6ad50';
      ctx.strokeStyle = '#75e4c8';
      ctx.lineWidth = 2;
      ctx.fill('evenodd'); ctx.stroke();
    }
  }
  ctx.strokeStyle = '#edba69';
  ctx.lineWidth = 2;
  for (const site of areas.flatMap(area => area.sites)) {
    const [x,y] = point(site.lon, site.lat);
    ctx.beginPath(); ctx.moveTo(x-4,y); ctx.lineTo(x+4,y);
    ctx.moveTo(x,y-4); ctx.lineTo(x,y+4); ctx.stroke();
  }
  ctx.fillStyle = '#edf3f9';
  ctx.font = 'bold 12px sans-serif';
  ctx.fillText('N ↑', width - 32, 19);
  markers.innerHTML = areas.map(area => {
    const [x,y] = point(area.centroid_lon, area.centroid_lat);
    const mood = ['stale','offline'].includes(area.pressure.status) ? 'warn' : '';
    return '<button class="map-marker ' + mood + (area.dma_id === active.dma_id ? ' selected' : '') +
      '" data-map="' + safe(area.dma_id) + '" style="left:' + x + 'px;top:' + y + 'px" aria-label="' +
      safe(area.name + ' · ' + area.pressure.status) + '" title="' + safe(area.name + ' · ' + area.pressure.status) + '"></button>';
  }).join('');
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
  return '<details lang="bn"><summary>বাংলায় সংক্ষিপ্ত নির্দেশনা</summary><p><strong>' +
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
    '</h4>' + (lines.length ? '<ul class="list small">' + lines.map(line => '<li>' + safe(line) + '</li>').join('') +
      '</ul>' : '<p class="small muted">' + empty + '</p>') + '</div>';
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
    '</summary><p class="small muted reference-snapshot">Snapshot <code>' + safe(snapshot.snapshot_id) + '</code></p>' +
    (details || '<dl class="sources small">' + historicalIds.map(([label, id]) => '<div><dt>' + safe(label) +
      '</dt><dd><code>' + safe(id) + '</code></dd></div>').join('') + '</dl>') + '</details>';
}

function diagnosticsSummary(diag) {
  if (!diag) {
    return '<details class="section"><summary>Statistical diagnostics (evidence only)</summary>' +
      '<p class="small muted">Statistical diagnostics unavailable in this snapshot.</p></details>';
  }
  const statusLabels = {ok:'Available', degraded:'Degraded · score withheld',
    insufficient_history:'Insufficient history', no_data:'No observations', unavailable:'Unavailable'};
  const mood = diag.status === 'ok' ? 'neutral' : 'warn';
  const provenance = diag.baseline_days + ' eligible baseline days (' + diag.baseline_supplied + ' supplied · ' +
    diag.baseline_generated + ' generated) · ' + diag.gap_baseline_days + ' gap points · ' +
    diag.cusum_observations + ' CUSUM observations';
  const forest = diag.isolation_forest_outlier == null ? 'Unavailable' :
    (diag.isolation_forest_outlier ? 'Outlier' : 'In-range') + ' (score ' + number(diag.isolation_forest_score, 4) +
    (diag.isolation_forest_features?.length ? ' · ' + diag.isolation_forest_features.join(', ') : '') + ')';
  return '<details class="section"><summary>Statistical diagnostics (evidence only)</summary>' +
    '<div class="panel-head" style="margin-top:8px"><p class="small muted">' + safe(provenance) + '</p>' +
    pill(statusLabels[diag.status] || diag.status, mood) + '</div>' +
    (diag.effective_flags?.length ? '<p class="small muted">Effective flags · ' + safe(diag.effective_flags.join(' · ')) + '</p>' : '') +
    '<dl class="sources small">' +
    '<div><dt>OLS night-flow slope</dt><dd>' + (diag.ols_slope_nf_per_day == null ? 'Unavailable' : number(diag.ols_slope_nf_per_day, 4) + ' kL/h/day') + '</dd></div>' +
    '<div><dt>OLS balance-gap slope</dt><dd>' + (diag.ols_slope_gap_per_day == null ? 'Unavailable' : number(diag.ols_slope_gap_per_day, 4) + ' kL/d/day') + '</dd></div>' +
    '<div><dt>Upper CUSUM (night flow)</dt><dd>' + (diag.cusum_nf_sigma == null ? 'Unavailable' : number(diag.cusum_nf_sigma, 3) + ' σ') + '</dd></div>' +
    '<div><dt>IsolationForest (prior fit)</dt><dd>' + safe(forest) + '</dd></div>' +
    '</dl><p class="small muted" style="margin-top:6px">' + safe(diag.note) + '</p></details>';
}

function evidence(area, action) {
  const t = area.temporal;
  const r = area.reports;
  const h = area.pressure;
  const current = t.latest;
  const baseline = (t.baseline_supplied || 0) + ' supplied · ' + (t.baseline_generated || 0) + ' generated days';
  const factors = action ? Object.entries(action.contributions).map(([key, value]) =>
    '<div class="factor"><span>' + safe(factorLabels[key]) + '</span><meter class="factor-' + safe(key) +
    '" min="0" max="40" value="' + value + '" aria-label="' + safe(factorLabels[key]) + ' contribution">' +
    number(value, 2) + '</meter><strong>' + number(value, 2) + '</strong></div>').join('') : '';
  const work = area.work_orders.map(order => '<li>' + safe(order.wo_id) + ' · ' + safe(order.status) + ' · ' +
    safe(order.assignee_role || 'Unassigned') + '</li>').join('');
  const alternatives = snapshot.entries.filter(item => item.id !== action?.id &&
    (item.dma_id === area.dma_id || (action?.action === 'acoustic' && item.action === 'acoustic'))).slice(0, 3);
  return '<div class="panel-head"><div><p class="eyebrow">Evidence drawer</p><h2>' + safe(area.name) +
    '</h2><span class="mono muted">' + safe(area.dma_id) + '</span></div>' + pressurePill(h.status) + '</div>' +
    (action ? '<div class="next evidence-next"><div class="panel-head"><strong>' + safe(action.title) + '</strong>' +
      confidencePill(action) + '</div><p>' + safe(action.reason) + '</p><small>' +
      safe(action.next_step) + '</small></div>' : '') +
    '<div class="facts"><div><span>Water-balance gap</span><strong>' + number(t.gap) + ' kL/d</strong></div>' +
    '<div><span>Minimum night flow</span><strong>' + number(current?.night_flow_kl_h) + ' kL/h</strong></div>' +
    '<div><span>Report groups</span><strong>' + Object.keys(r.groups).length + ' / ' + r.raw + '</strong></div></div>' +
    (current ? '<p class="small muted">Observed ' + safe(utc(current.ts)) + ' · quality ' +
      safe(current.data_quality_flags?.join(' · ') || 'unknown') + '</p>' : '') +
    (current?.quality_overlay ? '<p class="small">' + pill(current.quality_overlay.join(' · '), 'warn') +
      ' effective ' + safe(utc(current.quality_effective_at)) + '</p>' : '') +
    evidenceSignals(area, action) +
    '<div class="section"><div class="panel-head"><h3>Measurement trends</h3></div><div class="chart-box">' +
    '<canvas id="night-trend" class="chart" role="img" aria-label="Night flow and water-balance gap over time, with generated days marked">' +
    '</canvas><div class="chart-legend"><span class="legend-flow">Night flow · kL/h</span><span class="legend-gap">Balance gap · kL/d</span>' +
    '<span class="legend-generated">Generated day</span></div></div>' +
    '<p class="small muted">Eligible baseline: ' + safe(baseline) + '. Median night flow ' +
    number(t.flow_baseline, 2) + ' kL/h · median gap ' + number(t.gap_baseline, 2) + ' kL/d.</p>' +
    diagnosticsSummary(t.diagnostics) +
    recentMeasurements(t.series) + '</div>' +
    '<details class="section"><summary>Pressure and service exposure</summary><p class="small">Physical diagnosis · ' +
    safe(area.physical_confidence) + '</p>' +
    h.sensors.map(sensor => '<p class="small">' + safe(sensor.sensor_id || 'Unidentified sensor') + ' · ' +
      safe(sensor.feed_status) + (sensor.observed_at ? ' as of ' + safe(utc(sensor.observed_at)) : '') +
      (sensor.last_live_at ? ' · last live ' + safe(utc(sensor.last_live_at)) +
        ' · ' + safe(age(sensor.age_minutes)) + ' ago' : ' · last live unknown') + '</p>').join('') +
    (h.event ? '<p class="small">' + safe(h.event.event_id) + ' · ' + safe(h.event.severity) + ' · ' +
      safe(h.event.pressure_kpa) + ' kPa · ' +
      safe(h.event.ts_end && h.event.active === false ? 'ended ' + utc(h.event.ts_end) : 'opened ' + utc(h.event.ts_start)) + '</p>' : '') +
    '<p class="small">' + safe(area.sites.map(site => site.name).join(' · ') || 'No critical sites listed') + '</p></details>' +
    (action ? '<div class="section"><h3>' + (action.fallback ? 'Factors from the working roles' : 'Ranking contributions') +
      '</h3>' + factors + (alternatives.length ? '<details><summary>Alternative actions</summary><ul class="list">' +
      alternatives.map(item => '<li>' + safe(item.title + ' · ' + item.name) + ' · ' + number(item.score) + '</li>').join('') +
      '</ul></details>' : '') + '</div>' : '') +
    '<div class="section"><h3>Reports and work orders</h3>' +
    '<p class="small">' + safe(r.matcher || 'TF-IDF') + (r.matcher_fallback ? ' · fallback' : '') + ' · ' + r.raw + ' raw · ' + r.explicit_links + ' explicit repost links · ' + (r.reviewed_links?.length || 0) +
    ' confirmed by analyst · ' + r.service_groups + ' service groups</p>' +
    (r.items.length ? '<details><summary>Inspect reports and matching evidence</summary>' +
      (r.possible_duplicates.length && !historical ? '<label>Reviewing analyst<input id="review-actor" maxlength="80" placeholder="Name or operator ID"></label>' : '') + '<h4 class="report-subhead">Report groups</h4><ul class="list small">' +
      Object.entries(r.groups).map(([root, items]) => '<li><code>' + safe(root) + '</code> · ' + items.length +
        (items.length === 1 ? ' report' : ' reports · ' + safe(items.join(', '))) + '</li>').join('') +
      '</ul><h4 class="report-subhead">Original reports</h4>' +
      r.items.map(report => '<div class="rowline"><strong>' + safe(report.text) + '</strong><small>' +
        safe([report.report_id, report.channel, report.issue, report.location_method,
          report.duplicate_of && 'duplicate of ' + report.duplicate_of].filter(Boolean).join(' · ')) + '</small></div>').join('') +
      r.possible_duplicates.map((pair, index) => '<div class="rowline"><p class="small">Possible match · ' +
        safe(pair.matcher || r.matcher || 'TF-IDF') + (r.matcher_fallback ? ' · fallback' : '') + ' · similarity ' + number(pair.similarity, 3) + '</p>' +
        pair.reports.map(id => { const item = r.items.find(x=>x.report_id === id); return item ? '<blockquote>'+safe(item.text)+'<small>'+safe([id,utc(item.ts),item.landmark || area.name,item.channel].join(' · '))+'</small></blockquote>' : ''; }).join('') +
        (historical ? '' : '<div class="actions">' + ['merge','separate'].map(decision =>
          '<button type="button" class="btn" data-report-review="' + decision + '" data-pair="' + index +
          '" data-dma="' + safe(area.dma_id) + '">' + (decision === 'merge' ? 'Confirm repost' : 'Keep separate') +
          '</button>').join('') + '</div>') + '</div>').join('') + '</details>' : '') +
    banglaBrief(area, action) +
    (action ? handoffButton(action.id) : '') +
    (work ? '<ul class="list small">' + work + '</ul>' : '') + '</div>' +
    evidenceReferences(area, action) +
    (action ? '<div class="section"><h3>Case action</h3>' + transitionForm(action.id, action.case, action) +
      (action.case ? '<button type="button" class="text-button" data-view="cases">Open audit timeline</button>' : '') +
      '</div>' : '');
}

function drawTrend(series) {
  const canvas = document.querySelector('#night-trend');
  if (!canvas || !series.length) return;
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  const scale = window.devicePixelRatio || 1;
  canvas.width = width * scale;
  canvas.height = height * scale;
  const ctx = canvas.getContext('2d');
  ctx.scale(scale, scale);
  const daily = [...new Map(series.map(row => [row.ts.slice(0,10), row])).values()].slice(-32);
  const left = 32, right = width - 38, top = 13, bottom = height - 22;
  const xFor = index => left + index * (right - left) / Math.max(1, daily.length - 1);
  const levels = [top,(top + bottom)/2,bottom];
  ctx.strokeStyle = '#324252';
  for (const y of levels) {ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(right,y);ctx.stroke();}
  const firstSupplied = daily.findIndex(row => row.origin !== 'generated');
  if (firstSupplied > 0) {
    ctx.fillStyle = '#a5b8d015';
    ctx.fillRect(left, top, xFor(firstSupplied - .5) - left, bottom - top);
  }
  ctx.font = '10px system-ui';
  for (const [key, color, align] of [['night_flow_kl_h','#74e7cb','left'],['balance_gap','#a0b9ff','right']]) {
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
      ctx.arc(xFor(index), bottom - (row[key] - min) * (bottom - top) / (max-min), 2.7, 0, Math.PI*2);
      ctx.fillStyle = color;ctx.fill();
    });
    ctx.textAlign = align;
    ctx.fillStyle = color;
    levels.forEach((position,i) => ctx.fillText(number(max - (max-min) * i / 2), align === 'left' ? 1 : width - 1, position + 3));
  }
  ctx.fillStyle = '#a0aec1';
  ctx.textAlign = 'left';
  ctx.fillText(daily[0].ts.slice(5,10),left,height-4);
  ctx.textAlign = 'right';
  ctx.fillText(daily.at(-1).ts.slice(5,10),right,height-4);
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
  const info = incident ? '<p class="small">' + pill(incident.status.replaceAll('_',' '), 'neutral') + ' ' +
    safe('Owner ' + incident.owner + (incident.recipient ? ' · recipient ' + incident.recipient : '')) + '</p>' +
    (incident.work_block ? '<p class="hold-note small">' + safe(incident.work_block) + '</p>' : '') : '';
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
  const evidence = event.evidence ? '<details><summary>Evidence at decision time</summary><p class="small">' +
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
      pill(event.to) + '</div>' : '') +
    (context.length ? '<p class="timeline-context">' + safe(context.join(' · ')) + '</p>' : '') +
    (event.reason || event.notes ? '<p class="small">' + safe(event.reason || event.notes) + '</p>' : '') +
    (event.resolution ? '<p class="small muted">Resolution · ' + safe(event.resolution.replaceAll('_',' ')) + '</p>' : '') +
    (event.assignee_role ? '<p class="small muted">Assignee role · ' + safe(event.assignee_role) + '</p>' : '') +
    totals + evidence +
    (event.evidence_snapshot ? '<button type="button" class="text-button snapshot-link" data-command="snapshot:' +
      safe(event.evidence_snapshot) + '">Open recorded snapshot</button>' : '') + '</li>';
}

function handoffButton(id) {
  return '<button class="btn" type="button" data-review-tool="handoff" data-key="'+safe(id)+'">Bilingual handoff</button>';
}

function renderCases() {
  const cases = Object.values(snapshot.cases);
  const rows = cases.map(incident => '<div class="rowline"><h3>' + safe(incident.title + ' · ' + incident.name) + '</h3>' +
    '<p class="small">' + safe(incident.work_block || incident.next_step) + '</p>' + handoffButton(incident.id) + transitionForm(incident.id, incident,
      snapshot.entries.find(row => row.id === incident.id)) + '</div>').join('');
  const audit = [...snapshot.audit].reverse().filter(event =>
    auditFilter === 'all' || (auditFilter === 'cases' ? caseEvent(event) : !caseEvent(event))).map(timelineEvent).join('');
  const filters = [['all','All events'],['cases','Case and analyst'],['system','Replays and system']].map(([key, label]) =>
    '<button type="button" class="btn quiet" data-audit-filter="' + key + '" aria-pressed="' +
    (auditFilter === key) + '">' + label + '</button>').join('');
  workspace.innerHTML = '<div class="grid"><section class="panel"><h2>Human-owned cases</h2>' +
    (rows || '<p>Open an action in the shift queue to record the first case transition.</p>') +
    '</section><section class="panel"><div class="panel-head"><h2>Audit timeline</h2>' +
    '<a class="btn" href="/api/audit?download=true&amp;snapshot_id=' + encodeURIComponent(snapshot.snapshot_id) +
    '">Export JSON</a></div><div class="actions audit-filters" aria-label="Filter audit events">' + filters +
    '</div>' + (audit ? '<ol class="timeline">' + audit + '</ol>' : '<p>No matching events in this snapshot.</p>') +
    '<details><summary>Decision snapshots</summary><div class="queue">' +
    revisionList.slice(0,20).map(item => control('snapshot:' + item.snapshot_id, item.snapshot_id +
      (item.snapshot_id === snapshot.snapshot_id ? ' · viewing' : '') + ' · ' + utc(item.published_at))).join('') +
    '</div></details></section></div>';
}

function renderReplay() {
  const controls = scenarios.map(([id,title,detail]) => '<li><strong>' + safe(id + ' · ' + title) +
    '</strong><small>' + safe(detail) + '</small></li>').join('');
  const changes = snapshot.changes.slice(0, 12).map(change => '<div class="change"><strong>' +
    safe(change.name + ' · ' + change.action) + '</strong><p>' + safe(change.before ? 'Rank ' + change.before : 'New action') +
    ' → ' + safe(change.after ? 'rank ' + change.after : 'removed') + ' · ' + safe(change.reason) + '</p></div>').join('');
  const rejects = snapshot.rejects.map(row => '<li>' + safe('CSV line ' + row.row + ' · ' + row.code + ' · ' + row.field) + '</li>').join('');
  workspace.innerHTML = '<div class="grid"><section class="panel"><h2>Replay guide</h2><p class="muted">Applied ' +
    safe(snapshot.replays.join(' · ') || 'opening shift') + '</p><ul class="scenario-guide">' + controls +
    '</ul><div class="section actions">' + control('invalid','Run invalid ingest') + '<button class="btn" data-review-tool="benchmark">Masked-link benchmark</button><button class="btn" data-review-tool="roles">Role ablation</button>' +
    '</div><div class="section"><h3>Component failure</h3><div class="actions">' + control('citizen','Disable report role') +
    control('matcher','Disable ONNX') + control('ranker','Disable ranker') + control('restore','Restore components') + '</div></div>' +
    '<div class="section"><h3>Import observations or reports</h3><form class="form" id="csv-import">' +
    '<label>Source<select name="source"><option value="dma_metrics">DMA meters</option><option value="citizen_reports">' +
    'Citizen reports</option><option value="pressure_events">Pressure events</option></select></label>' +
    '<label>CSV file<input name="file" type="file" accept=".csv,text/csv" required></label>' +
    '<div><button class="btn primary">Validate and import</button></div></form></div></section>' +
    '<section class="panel"><h2>Latest decision changes</h2>' + (changes || '<p>No ranking changes in this snapshot.</p>') +
    (rejects ? '<div class="section"><h3>Rejected input rows</h3><ul class="list">' + rejects + '</ul></div>' : '') +
    '</section></div>';
  if (historical) workspace.querySelectorAll('button,input,select').forEach(control => {control.disabled = true;});
}

document.addEventListener('click', async event => {
  const button = event.target.closest('button');
  if (!button || busy) return;
  if (button.hasAttribute('data-clear-queue')) {
    Object.assign(queueFilters, {query:'', action:'', actionTitle:'', confidence:''});
    for (const id of ['queue-search', 'queue-action', 'queue-confidence']) document.getElementById(id).value = '';
    renderQueueResults(snapshot.entries);
    document.querySelector('#queue-search').focus();
    return;
  }
  if (button.dataset.view) {
    view = button.dataset.view;
    if (view === 'cases') {
      try { revisionList = await request('/api/snapshots'); }
      catch (error) { notice(error.message); }
    }
    render();
  }
  if (button.dataset.select) {
    selected = button.dataset.select;
    renderQueue();
    const replacement = Array.from(workspace.querySelectorAll('[data-select]')).find(node =>
      node.dataset.select === selected && node.className === button.className);
    if (matchMedia('(max-width: 940px)').matches) document.querySelector('#evidence')?.focus();
    else (replacement || workspace.querySelector('.queue-row.selected'))?.focus({preventScroll:true});
  }
  if (button.dataset.map) {selected = 'area:' + button.dataset.map; renderMap();}
  if (button.dataset.mapAction) {
    const act = button.dataset.mapAction;
    if (act === 'in') mapState.zoom = Math.min(16, mapState.zoom + 0.6);
    else if (act === 'out') mapState.zoom = Math.max(10.5, mapState.zoom - 0.6);
    else if (act === 'reset') resetMapViewport();
    else if (act === 'osm') mapState.osm = !mapState.osm;
    renderMap();
  }
  if (button.dataset.auditFilter) {
    auditFilter = button.dataset.auditFilter;
    renderCases();
    workspace.querySelector('[data-audit-filter][aria-pressed="true"]')?.focus();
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
  if (command === 'reset') {selected = null; update('/api/reset', {}, command);}
  else if (command === 'invalid') update('/api/invalid-ingest', {});
  else if (['citizen','ranker','matcher','restore'].includes(command)) update('/api/outage', {component: command === 'restore' ? null : command});
  else if (scenarios.some(([id]) => id === command)) update('/api/replays',
    {scenarios: command === 'E:closure' ? ['E'] : command.split('+'), closure_only: command === 'E:closure'}, command);
});

workspace.addEventListener('input', event => {
  if (event.target.id !== 'queue-search') return;
  queueFilters.query = event.target.value;
  renderQueueResults(snapshot.entries);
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
  renderQueueResults(snapshot.entries);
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
  if (snapshot && view === 'map') {
    const area = snapshot.areas.find(item => selected === 'area:' + item.dma_id) || snapshot.areas[0];
    drawMap(area);
    drawTrend(area.temporal.series);
    return;
  }
  if (!snapshot || view !== 'queue') return;
  const row = snapshot.entries.find(entry => entry.id === selected);
  const area = snapshot.areas.find(item => item.dma_id === row?.dma_id || selected === 'area:' + item.dma_id);
  if (area) drawTrend(area.temporal.series);
});
request('/api/queue').then(data => {snapshot = data; render();}).catch(error => {
  workspace.setAttribute('aria-busy','false');
  notice(error.message);
});

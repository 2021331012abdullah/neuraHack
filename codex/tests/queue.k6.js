import http from 'k6/http';
import { check, sleep } from 'k6';
import { Counter } from 'k6/metrics';

const beforeReplay = new Counter('queue_before_replay');
const afterReplay = new Counter('queue_after_replay');
const expectReplay = __ENV.EXPECT_REPLAY === '1';
export const options = {
  vus: Number(__ENV.VUS || 10),
  duration: __ENV.DURATION || '60s',
  thresholds: {
    http_req_failed: ['rate<0.01'], http_req_duration: ['p(95)<250'], checks: ['rate==1'],
    ...(expectReplay ? {queue_before_replay: ['count>0'], queue_after_replay: ['count>0']} : {}),
  },
};

export default function () {
  const response = http.get(__ENV.QUEUE_URL || 'http://127.0.0.1:8000/api/queue', { timeout: '5s' });
  let body;
  try { body = response.json(); } catch (_) { body = null; }
  if (body?.replays?.includes('C')) afterReplay.add(1);
  else beforeReplay.add(1);
  check(response, {
    'HTTP 200': result => result.status === 200,
    'queue shape': () => typeof body?.policy_version === 'string' &&
      typeof body?.snapshot_id === 'string' && Array.isArray(body?.areas) && body.areas.length === 8 &&
      Array.isArray(body?.entries) && body.entries.length > 0 &&
      body.entries.every((row, index) => row.rank === index + 1 && typeof row.score === 'number'),
    'C status remains per DMA': () => !body?.replays?.includes('C') ||
      ['DMA-GUL-014:stale', 'DMA-MDP-007:offline', 'DMA-DHN-003:live'].every(
        item => body.areas.some(area => area.dma_id + ':' + area.pressure.status === item)),
  });
  sleep(.2);
}

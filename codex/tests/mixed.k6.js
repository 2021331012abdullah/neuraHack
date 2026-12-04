import http from 'k6/http';
import { check, sleep } from 'k6';
import { Counter } from 'k6/metrics';
const writes = new Counter('accepted_report_writes');
const base = __ENV.DESK_URL || 'http://localhost:8000';
export const options = {
  scenarios: {
    readers:{executor:'constant-vus',vus:49,duration:'60s',exec:'readQueue'},
    writer:{executor:'constant-vus',vus:1,duration:'60s',exec:'writeReport'}
  },
  thresholds:{http_req_failed:['rate<0.01'],checks:['rate==1'], 'http_req_duration{endpoint:queue}':['p(95)<250'],accepted_report_writes:['count>0']}
};
export function readQueue(){
  const res=http.get(base+'/api/queue',{tags:{endpoint:'queue'}});
  check(res,{'ranked response':r=>r.status===200 && r.json('entries.0.rank')===1});
  sleep(.2);
}
export function writeReport(){
  const id='MIX-'+__ENV.RUN_ID+'-'+__ITER;
  const contents='report_id,ts,channel,text,language,landmark,dma_id_hint\n'+id+',2025-12-01T17:45:00Z,app,Low pressure at clinic,en,Beribadh,DMA-GUL-014\n';
  const res=http.post(base+'/api/ingest',JSON.stringify({source:'citizen_reports',contents}),
    {headers:{'Content-Type':'application/json'},tags:{endpoint:'ingest'}});
  const ok=check(res,{'one report accepted':r=>r.status===200 && r.json('audit').slice(-1)[0].accepted===1});
  if(ok) writes.add(1);
  sleep(5);
}

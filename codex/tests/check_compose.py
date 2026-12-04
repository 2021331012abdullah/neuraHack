"""Exercise a fresh, dedicated Compose project. Retain its volume for inspection."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
from uuid import uuid4
import httpx

ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--docker", default="docker")
    p.add_argument("--k6", default="k6")
    p.add_argument("--port", type=int, default=18774)
    p.add_argument("--results",type=Path,required=True)
    args=p.parse_args()
    out=args.results.resolve()
    out.mkdir(exist_ok=True,parents=True)
    project="desk-verify-"+uuid4().hex[:8]
    env=dict(os.environ,NEURAHACK_PORT=str(args.port),GEMINI_MODE="off",GEMINI_API_KEYS="",GEMINI_API_KEY="")
    docker=[args.docker,"compose","-p",project]
    base=f"http://127.0.0.1:{args.port}"
    def compose(*command):
        subprocess.run([*docker,*command],env=env,cwd=ROOT,check=True,timeout=400)
    def api(method,path,**kwargs):
        r=httpx.request(method,base+path,timeout=20,**kwargs)
        r.raise_for_status()
        return r.json()
    def load(file, label, flags, replay=False):
        target=out/(label+".json")
        with (out/(label+".log")).open("w",encoding="utf8") as log:
            cmd=[args.k6,"run","--quiet","--no-color","--summary-export",str(target)]
            for key,value in flags.items(): cmd.extend(["-e",f"{key}={value}"])
            proc=subprocess.Popen([*cmd,str(ROOT/"tests"/file)],stdout=log,stderr=log)
            try:
                if replay:
                    time.sleep(20)
                    assert "C" in api("POST","/api/replays",json={"scenarios":["C"]})["replays"]
                if proc.wait(timeout=110):
                    raise RuntimeError(f"Load thresholds failed. See {label}.log")
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=15)
    try:
        compose("up","--build","-d","--wait","--wait-timeout","120","app")
        start=api("GET","/api/queue")
        assert "ONNX v4" in api("GET","/ready")["matchers"]
        for users in (10,25):
            load("queue.k6.js",f"k6-{users}-vu",{"QUEUE_URL":base+"/api/queue","VUS":users,"DURATION":"60s","EXPECT_REPLAY":int(users==25)},users==25)
            print("Passed readers:",users,flush=True)
        load("mixed.k6.js","k6-50-mixed",{"DESK_URL":base,"RUN_ID":project})
        active=api("GET","/api/queue")
        assert active["audit"] and active["replays"]==["C"]
        compose("restart","app")
        compose("up","-d","--wait","--wait-timeout","120","app")
        assert api("GET","/api/queue")==active
        assert api("GET","/api/queue",params={"snapshot_id":start["snapshot_id"]})==start
        image=subprocess.check_output([args.docker,"image","inspect","neurahack-waterops:desk-v4.1","--format","{{.Id}}"],text=True).strip()
        (out/"deployment.json").write_text(json.dumps({"image":image,"build":api("GET","/ready")["build"],"initial_snapshot":start["snapshot_id"],"restored_snapshot":active["snapshot_id"],"audit_events":len(active["audit"]),"restart_verified":True},indent=2))
        print("Passed 50-VU mixed traffic, restart and historical snapshot retrieval.",flush=True)
    finally:
        compose("down")
if __name__=="__main__":
    main()

# Container load and restart verification

The test started a fresh Linux Compose project on Docker Desktop on December 4, 2026. The desk served a local SQLite database on the named container volume. The Windows k6 process sent requests over the published loopback port. Each trial ran for 60 seconds on a Ryzen 7 5800H laptop. The queue path reads the saved decision snapshot. Ingest recomputes the affected snapshot through the production pipeline. These figures describe this machine and fixture.

| Trial | HTTP requests | Requests/s | Queue median, ms | Queue p95, ms | HTTP errors | Failed content checks |
|---|---:|---:|---:|---:|---:|---:|
| 10 queue readers | 2,913 | 48.41 | 3.92 | 6.81 | 0 | 0 |
| 25 queue readers + C replay | 7,277 | 120.87 | 4.11 | 7.57 | 0 | 0 |
| 49 queue readers + 1 report writer | 14,329 | 235.81 | 4.24 | 8.76 | 0 | 0 |

During the 25-reader trial Scenario C applied after 20 seconds. k6 observed 2,450 responses before the replay and 4,827 after it. Checks included rank order and per-DMA pressure states. The mixed trial accepted 12 report writes. The first mixed trial encountered four EOFs on the five-second idle writer. Setting the server keep-alive timeout to 30 seconds and repeating all three trials resolved the failure on this setup.

The container restarted with the original opening snapshot, final snapshot and audit accessible. A second clean-container trial assigned CREW-N1 to a named coordinator, applied B+C, verified the resulting work hold and reopened the exact assignment and audit after restart.

Build `desk-v4.1`, policy `1.0.2`, report embedder `ONNX v4 qint8`. Verified local image ID `sha256:a0fdab1dea01ad1f41b68d76aa008df85d059d734849f0731abea3e21bb7413b`.

Run from the project root with Docker and k6 on PATH:

```sh
python tests/check_compose.py --results state/container-verification
```

The harness uses its own Compose project and port 18774. Override the port with `--port`. A clean project volume is retained for inspection. Single-host checks use a 200 ms reader pause and one write every five seconds. The acceptance limits are zero failed content checks, fewer than 1% HTTP errors, and queue p95 below 250 ms.

[10-reader raw data](k6-10-vu.json) · [25-reader raw data](k6-25-vu.json) · [Mixed raw data](k6-50-mixed.json) · [Restart evidence](deployment.json) · [Case and crew restart evidence](case-restart.json)

# SWE-bench Verified with a local model, rootless podman, no root

The agent is [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent); the model is any OpenAI-compatible server
(llama-server). The containers can run on another machine than the model; podman works without root (tested on SteamOS).

```
python3 -m venv .venv && .venv/bin/pip install swebench mini-swe-agent   # Python 3.11 recommended
systemctl --user start podman.socket                                       # Docker-compatible API for the grader
export DOCKER_HOST=unix:///run/user/$(id -u)/podman/podman.sock
export OPENAI_API_KEY=none MSWEA_COST_TRACKING=ignore_errors
# edit local.yaml: api_base = your llama-server, e.g. http://127.0.0.1:8080/v1
mini-extra swebench --subset verified --split test --filter '<regex of instance ids>' \
  -c swebench.yaml -c local.yaml -o runs/mine -w 1
python -m swebench.harness.run_evaluation -d SWE-bench/SWE-bench_Verified -p runs/mine/preds.json \
  --max_workers 2 -id mine
```

Check the grader first with the reference fixes: `run_evaluation ... -p gold -i <ids>` must resolve every instance.

Gotchas we hit:
- swebench 5.x needs the dataset name `SWE-bench/SWE-bench_Verified` (it carries the `image` field).
- psf/requests instances fail even with the gold patch when their tests cannot reach httpbin over HTTPS; leave them out.
- Rootless podman: an image with files owned by a UID beyond your subuid range fails to unpack; add
  `ignore_chown_errors = "true"` under `[storage.options.overlay]` in `~/.config/containers/storage.conf`.
- The default step limit of mini-swe-agent's swebench config is 250; with a 32k-context model 100 is a good cap
  (60 cut off a correct fix before it was submitted).
- Processes started with `nohup ... &` from an ssh session can be killed when the session closes; use
  `systemd-run --user`.

## Compaction (mini-swe-agent)

With a 32k window most failed runs died from a context overflow, not a wrong fix. `compact_swebench.py` runs the stock SWE-bench runner with one change: when the conversation nears 26k tokens (the server's own count), a separate call writes a progress note (issue, findings, exact changes, what was verified, next step) and the conversation restarts from the task plus that note; the container keeps every file change. Same model, same 20 instances: 7/20 resolved without, 13/20 with.

```
COMPACT_AT_TOKENS=26000 python compact_swebench.py swebench --subset verified --split test --filter <ids> \
  -c swebench.yaml -c local.yaml -c agent.step_limit=150 -o runs/compact -w 1
```
Idea from "You don't need long context" (arXiv 2611.05306).

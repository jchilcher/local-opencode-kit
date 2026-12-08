# local-opencode-kit

Make a local open-weight model behave more like a persistent coding agent inside [opencode](https://opencode.ai):
test, fix, re-check against the spec, and only then stop. Built and measured on one consumer machine (RTX 4060 8 GB,
32 GB RAM, later 48 GB) with Qwen3.6-35B-A3B through llama.cpp, plus the benchmark and grading tools used to measure it.

**Status: v1.** Measured on one consumer machine; see the results below.

![Replay of a real session: the agent writes the code and its own test, the test fails, the agent fixes the bug](docs/demo.gif)

A replay of one real session on that machine, sped up (about 2 minutes of work in 46 seconds). One of the runs that
went well: not every task does, see the results below. Write-up: <https://techloom.it/blog/local-model-coding-agent-opencode-8gb-gpu/>

## What is in it

| path | what |
|---|---|
| `opencode/agent/lean.md` | short agent prompt for small-context local models: understand, change, verify, iterate; files under ~200 lines, no shell heredocs |
| `opencode/agent/tdd.md` | test-first variant: write tests, see them fail, implement, re-check against the spec |
| `opencode/plugin/verify-loop.js` | in interactive sessions (needs `OPENCODE_VERIFY=1` for `lean`; on by default for `tdd`): re-prompts when the agent stops with failing or unrun checks, then sends one spec re-check turn |
| `opencode/plugin/tdd-guard.js` | for the `tdd` agent: blocks source edits until a test file exists and has been run; blocks shell writes into code files |
| `opencode/plugin/size-guard.js` | for `lean`/`tdd`: blocks any single write or edit that adds more than 250 lines to a code file (long writes break the tool call or hit the output cap) |
| `opencode/oc-run.ps1`, `oc-run.sh` | `opencode run` plus spec re-check turns (scripted runs exit on idle, so the plugin cannot re-prompt there) |
| `opencode/opencode.local.json` | provider config for a plain llama-server at `http://127.0.0.1:8080/v1` |
| `docs/using.md` | **start here**: how this model differs from a frontier model, how to give it work it can finish, and what to do when it goes wrong |
| `docs/hardware.md` | llama-server flags for a 35B MoE on 8 GB VRAM, opencode limits, measured speeds |
| `bench/` | headless opencode benchmark: 12 small tasks with hidden tests, 4 larger projects with a hidden test ladder, mutation-based test quality check |
| `swebench/` | SWE-bench Verified with a local model and rootless podman; `compact_swebench.py` adds compaction to mini-swe-agent |

## Quick start (Windows, NVIDIA)

You need an NVIDIA card with 8 GB or more, at least 32 GB of RAM (tested with 48 GB; close other large programs) and 30 GB of free disk. The download is about 24 GB.

1. Download this repository ([ZIP](https://github.com/jchilcher/local-opencode-kit/archive/refs/heads/main.zip)) and unzip it.
2. Double-click `setup.cmd`. Windows may warn about a downloaded script: read `setup.ps1` first if you like, then choose
   "More info" and "Run anyway".
3. When it says Done, double-click **Local Coding AI** on your desktop. Quit opencode and the model stops, so your GPU is
   free for games again.

The setup downloads pinned, checksummed copies of llama.cpp, opencode and
[Qwen3.6-35B-A3B](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-MTP-GGUF) (Unsloth's Q4_K_M with the draft layer), installs the agents
and plugins below (an existing `opencode.json` is backed up), and tests that the model answers. It installs under
`%LOCALAPPDATA%\local-coding-ai`; to uninstall, delete that folder and the shortcut; the agents and plugins are in `~/.config/opencode` (`agent/lean.md`, `agent/tdd.md`,
`plugin/*.js`, `bin/oc-run.ps1`), and `opencode.json.bak-*` holds your previous config. Tested on one machine (RTX 4060 8 GB,
Windows 10). The settings for larger cards are estimates. The result tables below were measured with a different Q4_K_M
file of the same model, at temperature 0.3; the agent now ships with 0.6 and top-p 0.95.

## Manual install

1. Start llama-server with the model (see `docs/hardware.md`).
2. Windows: `powershell -ExecutionPolicy Bypass -File install.ps1` - Linux/macOS: `sh install.sh`.
   Both copy the agents and plugins into `~/.config/opencode` and add a `local` provider (an existing `opencode.json`
   is backed up and kept).
3. Set `OPENCODE_VERIFY=1` (PowerShell `$env:OPENCODE_VERIFY = '1'`, bash `export OPENCODE_VERIFY=1`), then
   `opencode --agent lean` (or `--agent tdd`). Without it the verify loop stays off for `lean`. For scripted runs: `oc-run.ps1 "task"` / `oc-run.sh "task"`.
4. Read `docs/using.md` before your first real task: this model needs work handed to it differently than a frontier model.

## Context size: 64k since 2026-12-08

We replayed 9 shipped bug fixes from two private TypeScript projects as agent tasks. A run passed only if the real
fix's tests passed and no other test broke.

| context | runs passed | context overflows | runs that hit the 20-minute limit |
|---|---|---|---|
| 32k | 2 of 13 | 91 | 8 |
| 64k (KV cache `q8_0`) | **11 of 18** | 14 | 1 |

At 32k the agent read a few large files, ran out of room, compacted, forgot them and read them again. At 64k, 6 of the 7
failures still reported success, so run the tests yourself. One machine and one model, 1-2 runs per task. The kit now
uses 64k; with `q8_0` the cache takes about the same video memory as 32k did.

## Earlier results (Qwen3.6-35B-A3B Q4_K_M, 32k context)

| experiment | result |
|---|---|
| 12 held-out tasks, the shipped setup (`lean` + size-guard), 1 run | **11/12**; the miss is one test (the spec says ASCII digits); median 111 s per task |
| same, an earlier `lean` prompt without size-guard, 3 runs | 10/12 every run; the same two one-test misses each time; median ~100 s |
| same, `tdd` agent | 10/12, same misses, median 163 s: test-first is a process guarantee, not an accuracy gain here |
| spec re-check turn after the agent stops | one larger project went from 0 to 90/90 tests (the first run quit after 10 minutes without testing) |
| output cap 4096 -> 8192 tokens | one project from 0 to 41/90 (truncated file writes had overflowed the window) |
| 4 larger projects, mean score | 0.31 -> ~0.61 with both fixes; single runs vary a lot (one project: 43, 30, 40 of 100) |
| prompt optimization (GEPA, 78 rollouts) | best prompt 17/20 vs 30/36 for the hand-written one on held-out tasks: no real gain, 30% slower |
| splitting big tasks into per-file sessions | 0/2 (vs 40 and 41 in one session): the model ignored the per-part size limits |
| hidden test quality (mutation score) | 0.865-1.0 per task, no flaky tests |
| SWE-bench Verified, 20 easy instances (mini-swe-agent) | **7/20 resolved (35%)**; most unresolved runs died from a context-window overflow, not a wrong fix |
| same 20, with end-of-conversation compaction (`swebench/compact_swebench.py`) | **13/20 resolved (65%)**: +8 gained, 2 lost. When the context nears 26k of 32k tokens the model writes a progress note and continues in a fresh conversation |
| final setup vs. old prompt, 4 larger projects (head-to-head) | `lean` + size-guard: mean 0.47, 115 min; old prompt: 0.45, 145 min. Same score, 20% faster; without size-guard the new prompt collapsed (1/100) |

## Reproduce

```
cd bench
python opencode_bench.py --model local/qwen3.6-35b-a3b --agent lean --modes implement --label lean-r1
python opencode_bench.py --model local/qwen3.6-35b-a3b --agent lean --tasks hard --modes implement \
  --timeout 2400 --recheck 3 --label hard-r1
python test_quality.py --out results/test_quality
```
Needs Python 3.10+ with pytest, and opencode on PATH. Results land in `results/ocbench/<label>/results.jsonl`.

## License

MIT

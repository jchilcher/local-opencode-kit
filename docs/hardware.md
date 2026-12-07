# Hardware guide: a 35B MoE coding model on one 8 GB GPU

Measured on: RTX 4060 8 GB, 32 GB RAM, Windows 10, llama.cpp build b12900 (CUDA), Qwen3.6-35B-A3B Q4_K_M.

## Current settings (used by `setup.ps1`)

llama.cpp b13016, 32k context, `--n-cpu-moe 34 --fit off -fa on -ub 1024 -np 1 --jinja --top-k 20
--spec-type draft-mtp --spec-draft-n-max 3`, thinking off. On the RTX 4060 8 GB with 48 GB RAM this decodes at about
50 tokens/s with speculative decoding. The section below is the earlier, simpler setup without it.

## llama-server

```
llama-server -m Qwen3.6-35B-A3B-Q4_K_M.gguf -c 32768 -ngl 99 --n-cpu-moe 30 -fa on -np 1 --jinja \
  -t <physical cores> --host 127.0.0.1 --port 8080
```

| flag | why |
|---|---|
| `-ngl 99 --n-cpu-moe 30` | all layers on the GPU except the expert weights of 30 layers, which stay in system RAM. Only ~3B parameters are active per token, so this runs at usable speed. `--n-cpu-moe 41` frees more VRAM (lean mode) at some speed cost. |
| `-c 32768` | opencode's own system prompt is ~11k tokens; 16k leaves too little room for files and test output. |
| `-fa on` | flash attention: smaller KV cache, needed to fit 32k. |
| `-np 1` | one slot. Two clients take turns and evict each other's prompt cache, so run benchmarks one at a time. |
| `--jinja` | the model's own chat template, needed for tool calls. |

Measured: ~27-30 tokens/s generation, 6.8 GB VRAM with `--n-cpu-moe 30` (ctx 12k; lower with 41), ~19 GB RAM
working set for the server. With the model loaded, about 2 GB of a 32 GB machine stays free: do not run Docker or other
large jobs on the same box.

## opencode limits (opencode.json)

```json
"limit": { "context": 32768, "output": 8192 }
```

- **output 8192, not 4096.** With 4096 the model's long file writes were cut off mid-call; the conversation then grew
  past the window and opencode re-sent the same 33k-token request 1,371 times without compacting (HTTP 400). Raising
  the cap took that project from 0 to 41/90 tests.
- **context = the server's -c.** opencode compacts against this number; if it is larger than the server's window,
  requests fail instead of compacting.

## Tips

- Keep files under ~200 lines (the `lean` and `tdd` agents ask for this): a 500-line file written in one call takes
  minutes of generation and hits the output cap.
- Write files with opencode's write/edit tools, not shell heredocs: quoting breaks code, especially on Windows.
- `opencode run` exits on idle: use `oc-run.ps1` / `oc-run.sh` for the spec re-check turn in scripted runs.

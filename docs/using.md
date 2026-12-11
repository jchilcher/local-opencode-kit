# Working with a local model in opencode: what to expect and how to succeed

This kit makes Qwen3.6-35B-A3B (4-bit, 64k context, one 8 GB GPU) a usable coding agent. It is not a drop-in for a
frontier model like Claude, and working with it the same way will disappoint you. This page says where it falls short,
how to hand it work it can finish, and what to do when it goes wrong. Every rule here comes from a measured failure.

## What is different

| | This setup | A frontier model (e.g. Claude in Claude Code) |
|---|---|---|
| Context | 64k tokens, of which opencode's own system prompt takes ~11k | 200k to 1M |
| Speed | ~27-30 tokens/s writing; re-reading a long prompt takes seconds to minutes | many times faster |
| Long-range attention | loses track of details stated far back in a long session | holds them much better |
| Reading a spec | follows the gist, misses qualifiers ("ASCII digits only", "exactly", "at most") | catches most of them |
| Following instructions | ignores rules in the prompt under pressure (file size, "write in parts") | follows them reliably |
| Persistence | stops early, sometimes without running its own tests | keeps going until checks pass |
| Consistency | the same task can score 90/90 in one run and 32/90 in the next | much steadier |
| Tool calls | a very long single write can break the tool call (JSON error) | rare |
| Other features | no web search, no image input, no subagents in the `lean`/`tdd` agents | all of these |

What it does well: small to medium, well-specified tasks (a function, a module, a bug with a reproducible test) with
tests to check against. On our 12-task benchmark it passed 11 of 12 in the one run of the shipped setup (10 of 12 in three runs of an earlier prompt). On 20 easy SWE-bench issues it
resolves 13 with compaction.

## The setup that works

If you used `setup.cmd` (Windows), all of this is already set: the desktop shortcut turns the verify loop on and starts
the `lean` agent. The points below are for manual installs and for knowing what it does.

- **Turn the verify loop on:** set `OPENCODE_VERIFY=1` before starting opencode. It is off by default for `lean`
  (on by default only for `tdd`); without it you get neither the failure re-prompts nor the re-check turn.
- **Agent:** `opencode --agent lean` for everyday work, `--agent tdd` when you want tests written first (same success
  rate in our runs, about 60% slower, but you always get a test file).
- **Plugins** (installed by `setup.ps1`, `install.ps1` or `install.sh`): `verify-loop` re-prompts when the agent stops with failing
  or unrun checks and then adds a "check against the spec" turn (up to 2); `size-guard` refuses single writes over 250 lines;
  `tdd-guard` blocks source edits before a test exists (only for `tdd`).
- **Limits:** context 65536 and output 8192 in `opencode.json`, matching the server's `-c`. With output 4096 long
  writes were cut off and one project scored 0; with a context limit larger than the server's, requests fail instead
  of compacting.
- **Scripted runs** (`opencode run`): use `oc-run.ps1` / `oc-run.sh`. `opencode run` exits as soon as the agent goes
  idle, so the plugin's re-check never lands there; the wrapper adds it. That one turn once took a project from 0 to 90/90, but it is off by default: on 28 later runs it cost 16% of passes per hour for 1 extra pass. Turn it on with `-Recheck 3` (`RECHECK=3`).

## First step on a real project: give it your tests (verify-cmd)

The model iterates until *its own* checks pass. When it misreads the spec, it writes the same mistake into its test and
its code, everything passes, and it stops, confidently wrong. The fix is to let it iterate against *your* tests:

1. In the project root, create `.opencode/verify-cmd` with one line, the command that runs your real tests, e.g.
   `python -m pytest -q` or `npm test`. (Or set `OPENCODE_VERIFY_CMD` to that command.)
2. Turn the verify loop on for the `lean` agent: set `OPENCODE_VERIFY=1` before starting opencode
   (PowerShell `$env:OPENCODE_VERIFY = '1'`, bash `export OPENCODE_VERIFY=1`). The `tdd` agent has it on by default.
3. Work in an interactive session (`opencode`), not `opencode run`, which exits before the plugin can act.

Each time the agent stops after changing files, the plugin runs that command. If it fails, the agent gets the failing
output and is told to fix the cause and run it again, up to 5 times (`OPENCODE_VERIFY_MAX`). When it passes, a spec
re-check turn follows (a second one if that turn changed files; `OPENCODE_RECHECK`, default 2). Keep the command fast (seconds) and read-only: it runs every time the agent stops. The plugin
logs what it did to `opencode-verify-loop.log` in your temp folder.

**What we measured** (one run per row; two tasks the model usually misses by one test):

| Where the tests were | Task | Result | Failing checks fed back | Time |
|---|---|---|---|---|
| in the project | INI parser | 14/14 | 1 | 7 min |
| outside the project | INI parser | 14/14 | 1 | 23 min |
| in the project / outside | IPv4 validator | 20/20 | 0 (passed on its own, so this says nothing about verify-cmd) | 3 min |

In both INI runs the first check failed, the plugin sent the failure back, and the next check passed. No test file was
edited. This is two runs on one task: it shows the loop works, not how often it rescues a task. Moving the tests outside the
project does not hide them: the plugin's message includes the command, and the agent ran it itself and read the output.
The 23-minute run also had two context compactions; we did not isolate why it was slower. Tell the agent not to edit
your tests.

## Giving it work it can finish

1. **One task per session, small enough to finish.** A function, a module under ~200 lines, one bug. Not "build the
   app". If a session runs past ~30-40 minutes or many tool calls, it is usually lost: start a fresh one with what it
   learned (see "Long sessions").
2. **Write the spec down, in a file.** Put requirements in `SPEC.md` (or the issue text) rather than only in chat.
   Name every function and its exact signature. Give examples with exact inputs and outputs. The model checks its
   work against the file in its re-check turn.
3. **Spell out the qualifiers and edge cases.** Its most common failure (16 of 30 analyzed failures) was a missed edge
   case, and the most stubborn was a qualifier: the spec said "ASCII digits", it used `str.isdigit()`, which also
   accepts other scripts' digits, in most runs. If an edge case matters, list it as an example.
4. **Give it tests, or ask for them first.** The success rate tracks whether it can run something that fails. Existing
   tests: name the command. No tests: use `--agent tdd`. "Done" without a test run means nothing with this model.
5. **Keep files small.** One file per concern, under ~200 lines. Whole-file rewrites of 500+ lines were its worst
   pattern: minutes of generation, cut-off tool calls, and broken code. The size guard enforces this; if it blocks the
   model repeatedly, split the work yourself.
6. **Point it at the right files.** Name the files and functions involved. It explores slowly and every file it reads
   costs scarce context.

## During a session

- **Let the re-check turn run.** After the agent says it is done, the plugin asks it to compare its code with the spec
  and re-run its tests. Most of our late fixes happened in that turn.
- **Read the test output yourself before accepting.** Its own tests share its misreadings of the spec: when it misreads
  a rule, it writes the same mistake into the test and the code. Your eyes on the edge cases are the real check.
- **Correct it with specifics.** "The spec says X but your code does Y for input Z" works. "It's wrong, fix it" sends it
  around in circles.
- **Run important tasks twice.** Variance is real; a second run in a fresh session often succeeds where the first
  failed. Keep the better result.
- **Expect pauses.** The first reply in a session processes ~11k tokens of system prompt; long conversations get slower
  as they grow. A minute of silence is normal; ten minutes with no tool calls is not.

## Long sessions and context

opencode trims old content by itself. On small tasks that is enough. In real projects with large files a 32k window
overflowed again and again, which is why the kit uses 64k; long sessions can still fill it. And a
trimmed conversation is a forgetful one: details from early in the session fade. So:

- **Start fresh rather than push on.** When a task spills over, ask the agent for a short progress note (what it
  found, what it changed, what is left), start a new session, and paste the note in. This is what took our SWE-bench
  agent from 7/20 to 13/20 (`swebench/compact_swebench.py` does it automatically for mini-swe-agent).
- **Do not paste huge logs.** Paste the failing test and the relevant 20-30 lines, not 2,000 lines of output.
- **Avoid reading whole large files.** Ask it to read the function it needs (`grep`, line ranges).

## When it goes wrong

| What you see | Likely cause | What to do |
|---|---|---|
| It says "done" but never ran tests | stops early (a known trait) | let the re-check turn run, or ask "run the tests and show the output" |
| `JSON parse error` / unterminated string on a write | one huge file in one tool call | size-guard should block it; split the file or ask for it in parts |
| The same request fails again and again, HTTP 400 | the conversation outgrew the server's context | check that opencode's `limit.context` equals the server's `-c`; start a fresh session with a progress note |
| Test files full of broken quoting (Windows) | it wrote files through shell heredocs | the `lean`/`tdd` prompts forbid it; remind it to use the write/edit tools |
| It rewrites the whole file for a one-line change | weak edit habits | ask for a minimal edit with the edit tool; size-guard limits the damage |
| It fixes the test instead of the code | gaming its own check | tell it the test reflects the spec and must not change |
| Passes its own tests, fails yours | it tested its own reading of the spec | set up verify-cmd with your tests (see above), or give it your failing case as an example |
| Very slow replies | the GPU is shared (a game, another job) or the session is long | close other GPU work; start a fresh session |
| Nothing happens at all | the model server is not running or still loading | check `http://127.0.0.1:8080/health` |

## When to use something stronger

Use this setup for well-specified, testable, contained work, where you would otherwise write the code yourself and the
tests can tell right from wrong. Reach for a frontier model (or do it yourself) for:

- work across many files or a large codebase at once,
- vague requirements that need judgment or clarifying questions,
- debugging that needs long chains of reasoning across logs and code,
- anything security-sensitive or hard to verify with tests,
- tasks where a 30% chance of a confident wrong answer is too expensive.

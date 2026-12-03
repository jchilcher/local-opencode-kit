// verify-loop: verify-before-finish for local models.
// Enabled when OPENCODE_VERIFY=1 (env). When the session goes idle after the agent changed files, it re-prompts if
//   - a project verify command exists (OPENCODE_VERIFY_CMD env, or the first line of .opencode/verify-cmd) and fails, or
//   - no verify command: the agent edited files after its last shell run (never re-checked), or its last run failed.
// At most OPENCODE_VERIFY_MAX (default 5) continuations per session. Never reads hidden tests; only what the agent sees.
// Spec re-check (2026-12-03): once checks pass, it sends one spec re-check turn (up to OPENCODE_RECHECK, default 2, only
// while the previous turn edited files); OPENCODE_RECHECK=0 turns it off. Also active for agent "tdd" without the env.
// Under `opencode run` none of this lands (the process exits on idle); use oc-run.ps1 / oc-run.sh there instead.
import fs from "node:fs"
import os from "node:os"
import path from "node:path"

const FAIL_RE = /(Traceback \(most recent call last\)|\bFAIL(ED)?\b|AssertionError|SyntaxError|NameError|TypeError|ValueError|ImportError|ModuleNotFoundError|\bError:|[1-9]\d* failed|exit code [1-9])/
const EDIT_TOOLS = new Set(["edit", "write", "patch", "multiedit"])

export const VerifyLoop = async ({ client, directory, $ }) => {
  try { fs.appendFileSync(path.join(os.tmpdir(), "opencode-verify-loop.log"), new Date().toISOString() + " init verify=" + process.env.OPENCODE_VERIFY + " dir=" + directory + "\n") } catch {}
  if (process.env.OPENCODE_VERIFY === "0") return {}
  const ENV_ON = process.env.OPENCODE_VERIFY === "1"
  const RECHECK_MAX = parseInt(process.env.OPENCODE_RECHECK ?? "2", 10)
  const RECHECK = "Before finishing, check your work against the spec once more. 1) List every function, class, method, " +
    "exception and constant the spec names, and prove each exists with the exact name and signature the spec gives. " +
    "2) Check each example in the spec against your code. 3) Re-run your tests. Fix every mismatch you find. If everything " +
    "already matches, reply DONE and change nothing."
  const MAX = parseInt(process.env.OPENCODE_VERIFY_MAX || "5", 10)
  const state = new Map()
  const st = (id) => {
    if (!state.has(id)) state.set(id, { seq: 0, edit: 0, bash: 0, bashFailed: false, bashTail: "", continues: 0, rechecks: 0, recheckAt: -1, agent: undefined, model: undefined, busy: false })
    return state.get(id)
  }
  const log = (msg) => { try { fs.appendFileSync(path.join(os.tmpdir(), "opencode-verify-loop.log"), new Date().toISOString() + " [" + directory + "] " + msg + "\n") } catch {} }
  const verifyCmd = () => {
    if (process.env.OPENCODE_VERIFY_CMD) return process.env.OPENCODE_VERIFY_CMD
    try { return fs.readFileSync(path.join(directory, ".opencode", "verify-cmd"), "utf8").split(/\r?\n/)[0].trim() || null } catch { return null }
  }
  const tail = (s, n = 1500) => {
    const lines = String(s || "").split(/\r?\n/)
    const i = lines.findIndex((l) => FAIL_RE.test(l))
    return (i >= 0 ? lines.slice(Math.max(0, i - 3), i + 25) : lines.slice(-25)).join("\n").slice(-n)
  }

  return {
    "chat.message": async (input) => {
      const s = st(input.sessionID)
      if (input.agent) s.agent = input.agent
      if (input.model) s.model = input.model
    },
    "tool.execute.after": async (input, output) => {
      const s = st(input.sessionID)
      s.seq += 1
      if (EDIT_TOOLS.has(input.tool)) s.edit = s.seq
      if (input.tool === "bash") {
        s.bash = s.seq
        const exit = output?.metadata?.exit
        const text = String(output?.output ?? output?.metadata?.output ?? "")
        s.bashFailed = (typeof exit === "number" && exit !== 0) || FAIL_RE.test(text)
        s.bashTail = tail(text)
      }
    },
    event: async ({ event }) => {
      if (event.type !== "session.idle") return
      const id = event.properties.sessionID
      const s = st(id)
      if (!ENV_ON && s.agent !== "tdd") return
      if (s.busy || s.edit === 0 || s.continues >= MAX) return
      let text = null
      const cmd = verifyCmd()
      if (cmd) {
        const r = await $`${{ raw: cmd }}`.cwd(directory).nothrow().quiet()
        const out = r.stdout.toString() + r.stderr.toString()
        if (r.exitCode !== 0) text = `The project check \`${cmd}\` fails (exit ${r.exitCode}):\n\n${tail(out)}\n\nFind the cause, fix it, and run the check again until it passes. Then finish.`
        log(`check '${cmd}' exit ${r.exitCode}`)
      } else if (s.bash < s.edit) {
        text = "You changed files after your last test run (or never ran one). Before finishing, write or update a short test that checks the requirements and edge cases, run it, and fix anything that fails. Then finish with what you verified."
      } else if (s.bashFailed) {
        text = `Your last check failed:\n\n${s.bashTail}\n\nFix the cause and run the check again until it passes. Then finish.`
      }
      if (!text && s.rechecks < RECHECK_MAX && s.edit > s.recheckAt) {
        s.rechecks += 1
        s.recheckAt = s.seq
        text = RECHECK
        log(`recheck ${s.rechecks}/${RECHECK_MAX}`)
      }
      if (!text) { log(`idle: verified (edits ${s.edit}, last run ${s.bash}, rechecks ${s.rechecks})`); return }
      s.continues += 1
      s.busy = true
      log(`continue ${s.continues}/${MAX}: ${text.split("\n")[0].slice(0, 120)}`)
      try {
        await client.session.promptAsync({ path: { id }, body: { agent: s.agent, model: s.model, parts: [{ type: "text", text: `[verify-loop ${s.continues}/${MAX}] ${text}` }] } })
      } catch (e) { log("prompt failed: " + e) } finally { s.busy = false }
    },
  }
}

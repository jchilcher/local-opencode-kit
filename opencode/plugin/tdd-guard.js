// tdd-guard: enforce test-first for local models.
// Active for sessions of agent "tdd", or for every session when OPENCODE_TDD=1 (env); OPENCODE_TDD=0 turns it off.
// Rules, per session:
//   1. A source file (code extension, not a test) cannot be written or edited until a test file has been written in this
//      session AND a test command has run after that. The blocked tool call returns the reason to the model.
//   2. While active, shell writes into code files (heredoc, echo/cat redirect, tee) are blocked: use the write/edit tools.
// After ESCAPE (default 8) blocks in one session the guard stops blocking that session, so a confused model cannot
// burn its whole budget on refusals; every block and the escape are logged to %TEMP%/opencode-tdd-guard.log.
import fs from "node:fs"
import os from "node:os"
import path from "node:path"

const CODE_RE = /\.(py|pyi|js|mjs|cjs|ts|tsx|jsx|go|rs|java|kt|c|h|cc|cpp|hpp|cs|rb|php|swift|lua|sh|ps1)$/i
const TEST_RE = /(^|[\\/])(tests?|__tests__|spec)[\\/]|(^|[\\/])(test_[^\\/]*|[^\\/]*_test\.[a-z]+|[^\\/]*\.(test|spec)\.[a-z]+|conftest\.py)$/i
const TEST_CMD_RE = /\b(pytest|unittest|node\s+--test|npm\s+(run\s+)?test|npx\s+(vitest|jest|mocha)|vitest|jest|go\s+test|cargo\s+test|dotnet\s+test|mvn\s+test|gradle\s+test)\b|\b(python3?|py)(\s+-\S+)*\s+\S*test\S*\.py\b/i
const SHELL_WRITE_RE = /(?:>>?|\btee\s+(?:-a\s+)?)\s*["']?([^\s"'<>|;&]+)/g
const EDIT_TOOLS = new Set(["edit", "write", "multiedit", "patch"])
const ESCAPE = parseInt(process.env.OPENCODE_TDD_ESCAPE || "8", 10)

const isTest = (p) => TEST_RE.test(p.replace(/\\/g, "/"))
const isSource = (p) => CODE_RE.test(p) && !isTest(p)

function targets(tool, args) {
  if (!args) return []
  if (tool === "patch") {
    const t = String(args.patchText || args.patch || "")
    return [...t.matchAll(/^\*\*\* (?:Add|Update) File:\s*(.+)$/gm)].map((m) => m[1].trim())
  }
  return [args.filePath || args.file_path || args.path].filter(Boolean).map(String)
}

export const TddGuard = async ({ directory }) => {
  const mode = process.env.OPENCODE_TDD
  if (mode === "0") return {}
  const state = new Map()
  const pending = new Map()
  const st = (id) => {
    if (!state.has(id)) state.set(id, { agent: undefined, seq: 0, testWrite: 0, testRunOnce: false, blocks: 0, escaped: false })
    return state.get(id)
  }
  const log = (msg) => { try { fs.appendFileSync(path.join(os.tmpdir(), "opencode-tdd-guard.log"), new Date().toISOString() + " [" + directory + "] " + msg + "\n") } catch {} }
  const active = (s) => mode === "1" || s.agent === "tdd"
  const block = (s, id, why) => {
    s.blocks += 1
    if (s.blocks > ESCAPE) {
      if (!s.escaped) log(`${id} escape after ${ESCAPE} blocks`)
      s.escaped = true
      return
    }
    log(`${id} block ${s.blocks}: ${why.split("\n")[0]}`)
    throw new Error(`[tdd-guard] ${why}`)
  }

  return {
    "chat.message": async (input) => {
      if (input.agent) st(input.sessionID).agent = input.agent
    },
    "tool.execute.before": async (input, output) => {
      const s = st(input.sessionID)
      const args = output?.args
      if (input.callID) pending.set(input.callID, args)
      if (!active(s) || s.escaped) return
      if (input.tool === "bash") {
        const cmd = String(args?.command || "")
        for (const m of cmd.matchAll(SHELL_WRITE_RE)) {
          if (CODE_RE.test(m[1])) block(s, input.sessionID, `Do not write code files from the shell (${m[1]}). Use the write tool to create a file and the edit tool to change it.`)
        }
        return
      }
      if (!EDIT_TOOLS.has(input.tool)) return
      const src = targets(input.tool, args).filter(isSource)
      if (!src.length) return
      if (!s.testWrite) {
        block(s, input.sessionID, `Test first: write a test file (for example test_${path.basename(src[0]).replace(/\.\w+$/, "")}.py) that checks the requirements for ${path.basename(src[0])}, run it, then write the code. Source files are blocked until a test exists and has run.`)
      } else if (!s.testRunOnce) {
        block(s, input.sessionID, `Run your tests first (for example: python -m pytest -q) and read the failures, then write ${path.basename(src[0])}.`)
      }
    },
    "tool.execute.after": async (input, output) => {
      const s = st(input.sessionID)
      s.seq += 1
      const args = pending.get(input.callID) ?? input.args ?? {}
      pending.delete(input.callID)
      if (EDIT_TOOLS.has(input.tool) && targets(input.tool, args).some(isTest)) {
        if (!s.testWrite) log(`${input.sessionID} first test written`)
        s.testWrite = s.seq
      }
      if (input.tool === "bash" && TEST_CMD_RE.test(String(args.command ?? ""))) {
        if (s.testWrite && !s.testRunOnce) log(`${input.sessionID} tests run after test write`)
        if (s.testWrite) s.testRunOnce = true
      }
    },
  }
}

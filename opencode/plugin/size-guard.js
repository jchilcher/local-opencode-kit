// size-guard: keep single file writes small enough for local models (2026-12-03).
// Why: with a 32k window and an 8k output cap, a 500-line file written in one call takes minutes, can hit the output
// cap or break the tool-call JSON ("Unterminated string"), and the prompt rule "keep files under ~200 lines" was ignored
// in three runs. This blocks any single write or edit that adds more than OPENCODE_SIZE_MAX lines (default 250) to a
// code file and tells the model how to split it. Active for agents lean and tdd, or every session with
// OPENCODE_SIZE_GUARD=1 (0 turns it off). After OPENCODE_SIZE_ESCAPE (default 6) blocks in a session it stops blocking.
import fs from "node:fs"
import os from "node:os"
import path from "node:path"

const CODE_RE = /\.(py|pyi|js|mjs|cjs|ts|tsx|jsx|go|rs|java|kt|c|h|cc|cpp|hpp|cs|rb|php|swift|lua|sh|ps1)$/i
const MAX = parseInt(process.env.OPENCODE_SIZE_MAX || "250", 10)
const ESCAPE = parseInt(process.env.OPENCODE_SIZE_ESCAPE || "6", 10)
const lines = (s) => { s = String(s || ""); return s ? (s.match(/\n/g) || []).length + (s.endsWith("\n") ? 0 : 1) : 0 }

export const SizeGuard = async ({ directory }) => {
  const mode = process.env.OPENCODE_SIZE_GUARD
  if (mode === "0") return {}
  const state = new Map()
  const st = (id) => {
    if (!state.has(id)) state.set(id, { agent: undefined, blocks: 0 })
    return state.get(id)
  }
  const log = (m) => { try { fs.appendFileSync(path.join(os.tmpdir(), "opencode-size-guard.log"), new Date().toISOString() + " [" + directory + "] " + m + "\n") } catch {} }
  const active = (s) => mode === "1" || s.agent === "lean" || s.agent === "tdd"
  return {
    "chat.message": async (input) => {
      if (input.agent) st(input.sessionID).agent = input.agent
    },
    "tool.execute.before": async (input, output) => {
      const s = st(input.sessionID)
      if (!active(s) || s.blocks >= ESCAPE) return
      const a = output?.args || {}
      const file = String(a.filePath || a.file_path || a.path || "")
      if (!CODE_RE.test(file)) return
      const n = input.tool === "write" ? lines(a.content) : input.tool === "edit" ? lines(a.newString) - lines(a.oldString) : 0
      if (n <= MAX) return
      s.blocks += 1
      log(`${input.sessionID} block ${s.blocks}: ${input.tool} ${path.basename(file)} ${n} lines`)
      throw new Error(`[size-guard] This ${input.tool} adds ${n} lines to ${path.basename(file)}; the limit is ${MAX} per call. ` +
        `Long single writes fail with this model (output cap, broken tool-call JSON). Either split the code into several ` +
        `modules of at most about 200 lines each and import them, or write the first ${Math.min(150, MAX)} lines now and ` +
        `add the rest with further edit calls of at most ${MAX} lines each.`)
    },
  }
}

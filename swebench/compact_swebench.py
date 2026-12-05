"""mini-swe-agent SWE-bench runner with end-of-conversation compaction (2026-12-03).

Baseline finding: 6 of the first 10 easy20 instances ended in ContextWindowExceededError (32k window) after 43-58 steps,
with no patch; every instance that stayed inside the window submitted one. The idea is from "You don't need long
context" (arXiv 2611.05306, EoCC): when the conversation passes COMPACT_AT_TOKENS (default 22000, estimated at 3.5
chars/token), a separate call summarizes the work so far (task, findings, exact changes, what was verified, next
step), and the conversation restarts from the task plus that summary. The container keeps every file change, so only
the agent's memory is reset. Everything else is the stock runner, so baseline and compaction runs are comparable.
  python compact_swebench.py swebench --subset verified ... (same arguments as `mini-extra swebench`)
"""
import json
import os
import sys

import litellm
import minisweagent.run.benchmarks.swebench as sb
from minisweagent.run.benchmarks.utils.common import ProgressTrackingAgent

LIMIT = int(os.environ.get("COMPACT_AT_TOKENS", "26000"))
LOG_CHARS = int(os.environ.get("COMPACT_LOG_CHARS", "60000"))
SUMMARY = """You are continuing this task after your context filled up. Write a compact progress note for yourself
(at most 500 words) with these headings:
ISSUE: one or two sentences.
FINDINGS: the files, functions and line numbers that matter, and the cause of the bug if known.
CHANGES MADE: every edit already applied in /testbed, with the exact new code.
VERIFIED: what you ran and what it showed.
NEXT: the exact next steps, including creating patch.txt and submitting when the fix is verified.
Write only the note."""


def est_tokens(messages):
    return int(sum(len(json.dumps(m, default=str)) for m in messages) / 3.5)


def context_tokens(messages):
    """Real context size: the server's own count for the last reply (prompt + completion tokens) plus an estimate for
    the tool outputs added since. v1 estimated everything from the JSON dump at 3.5 chars/token, which overcounted
    escaped output so badly that it compacted at call 6 (2026-12-03)."""
    for k in range(len(messages) - 1, -1, -1):
        u = (((messages[k].get("extra") or {}).get("response") or {}).get("usage") or {})
        if u.get("prompt_tokens"):
            after = sum(len(str(m.get("content") or "")) for m in messages[k + 1:])
            return u["prompt_tokens"] + (u.get("completion_tokens") or 0) + int(after / 3.5)
    return int(sum(len(str(m.get("content") or "")) for m in messages) / 3.5)


def work_log(messages, limit=LOG_CHARS):
    """The conversation after the task as plain text: reasoning, commands, trimmed outputs. Keeps the newest part."""
    parts = []
    for m in messages:
        role = m.get("role")
        if role == "assistant":
            cmds = [json.loads(c["function"]["arguments"]).get("command", "") if isinstance(c.get("function", {}).get("arguments"), str)
                    else str(c.get("function", {}).get("arguments")) for c in (m.get("tool_calls") or [])]
            parts.append("ASSISTANT: " + (m.get("content") or "").strip()[:1500] + "".join(f"\n$ {c}" for c in cmds))
        elif role in ("tool", "user"):
            out = str(m.get("content") or "")
            parts.append("OUTPUT: " + (out[:1200] + (" ...[trimmed]... " + out[-400:] if len(out) > 1600 else out[1200:])))
    text = "\n\n".join(parts)
    return text if len(text) <= limit else "...[earlier steps trimmed]...\n" + text[-limit:]


class CompactingAgent(ProgressTrackingAgent):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.compactions = []

    def query(self) -> dict:
        if context_tokens(self.messages) > LIMIT and len(self.messages) > 4:
            self.compact()
        return super().query()

    def compact(self):
        task = self.extra_template_vars.get("task", "")
        cfg = self.model.config
        kw = {k: v for k, v in (cfg.model_kwargs or {}).items() if k not in ("parallel_tool_calls", "tools", "tool_choice")}
        kw["max_tokens"] = 1500
        resp = litellm.completion(model=cfg.model_name, messages=[
            {"role": "system", "content": "You write precise progress notes for a software engineer."},
            {"role": "user", "content": f"TASK:\n{task[:6000]}\n\nWORK LOG SO FAR:\n{work_log(self.messages[2:])}\n\n{SUMMARY}"}], **kw)
        note = (resp.choices[0].message.content or "").strip()
        before = context_tokens(self.messages)
        self.n_calls += 1
        self.messages = self.messages[:2] + [self.model.format_message(role="user", content=(
            "CONTEXT RESET: your earlier steps were compacted to save context. All your file changes in /testbed are "
            "still there. Your progress note:\n\n" + note + "\n\nContinue from here. Start with `cd /testbed && git diff` "
            "to see your current changes."))]
        self.compactions.append({"at_call": self.n_calls, "tokens_before": before, "tokens_after": context_tokens(self.messages),
                                 "note": note})
        self.progress_manager.update_instance_status(self.instance_id, f"compacted ({len(self.compactions)})")

    def serialize(self, *extra_dicts) -> dict:
        return super().serialize({"info": {"compactions": self.compactions}}, *extra_dicts)


sb.ProgressTrackingAgent = CompactingAgent  # process_instance builds its agent from this name

if __name__ == "__main__":
    if sys.argv[1:2] == ["swebench"]:
        sys.argv.pop(1)
    sb.app()

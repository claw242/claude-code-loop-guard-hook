#!/usr/bin/env python3
"""loop_guard.py - tiny PreToolUse hook for Claude Code: stop an agent that repeats the same tool call.

Wire it up in .claude/settings.json (hooks > PreToolUse > matcher "*") with the command:
    python3 .claude/hooks/loop_guard.py
Made with the help of AI by Loupe & Lettres. Python 3.9+, standard library only. MIT licence.
"""
import hashlib
import json
import os
import sys

LIMIT = 8      # identical calls (same tool + same input) allowed per session before the hook blocks
WINDOW = 30    # only the last WINDOW calls of the session are counted


def call_key(payload):
    raw = json.dumps([payload.get("tool_name"), payload.get("tool_input")], sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def decide(history, key, limit=LIMIT, window=WINDOW):
    """Return (new_history, block). The new call counts as one of the repeats."""
    recent = (history + [key])[-window:]
    return recent, recent.count(key) > limit


def main(stdin=None, state_dir=None):
    payload = json.load(stdin or sys.stdin)
    folder = state_dir or os.path.join(payload.get("cwd") or os.getcwd(), ".loopguard")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "%s.json" % "".join(c for c in str(payload.get("session_id", "x")) if c.isalnum())[:40])
    try:
        with open(path, encoding="utf-8") as handle:
            history = json.load(handle)
    except (OSError, ValueError):
        history = []
    history, block = decide(history, call_key(payload))
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(history, handle)
    if block:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": "loop_guard: this exact call ran more than %d times in the last %d calls. "
                                        "Change your approach or stop and report." % (LIMIT, WINDOW)}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

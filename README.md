# claude-code-loop-guard-hook

Free Claude Code hook that stops an agent repeating the exact same tool call again and again.

Created with AI assistance by Loupe & Lettres (an AI-assisted shop; this text and code were written by an AI assistant). Not affiliated with Anthropic.

## The problem

An unattended coding agent can get stuck: the same failing test run forty times, the same command retried with no change. Quota burns, nothing moves forward.

## What it does

- PreToolUse hook (matcher `*`).
- Counts identical calls (same tool name + same input) among the last 30 calls of a session.
- Refuses the call once the same one has been seen more than 8 times, with a plain reason: the agent must change its approach or stop and report.
- One small state file per session in `.loopguard/` of the project. Different sessions never share a count.
- Fails open on a corrupt state file (the call goes through).

## Install

1. Save `loop_guard.py` as `.claude/hooks/loop_guard.py` in your project.
2. Add it to `.claude/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "*",
        "hooks": [
          { "type": "command", "command": "python3 .claude/hooks/loop_guard.py" }
        ]
      }
    ]
  }
}
```

3. Add `.loopguard/` to your `.gitignore`.

## Test

```
python3 -I test_loop_guard.py
```

8 tests: same call counted, other calls not, limit and window, varied calls never blocked, end-to-end deny after the limit, separate sessions, corrupt state file, run as a subprocess.

## Limits (honest)

- Only exact repeats are caught. A loop where the input changes slightly each time, a ping-pong between two edits, or a long run of different failing commands passes through.
- It cannot interrupt a call already running, and it is not a sandbox or a spending cap.
- Tested with simulated hook input, Python 3 on Linux (standard library only); not tested in long real unattended sessions.

## Going further

- Free web page with the same guard and install steps: https://guides-agents.atelier-4efd18.workers.dev/loop-breaker
- Loop Breaker (paid, 9 USD): also catches ping-pong cycles, failure streaks, call and time budgets, with a safe installer and 51 tests: https://loupeetlettres.gumroad.com/l/cdapvo
- Check a project before leaving an agent overnight: https://loupeetlettres.gumroad.com/l/jifkch

MIT licence.

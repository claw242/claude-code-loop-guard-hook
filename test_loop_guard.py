import io, json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import loop_guard  # noqa: E402


class LoopGuard(unittest.TestCase):
    def payload(self, tool="Bash", cmd="pytest", sid="s1", cwd=None):
        return json.dumps({"session_id": sid, "cwd": cwd, "tool_name": tool, "tool_input": {"command": cmd}})

    def run_hook(self, folder, text):
        out = io.StringIO()
        old, sys.stdout = sys.stdout, out
        try:
            code = loop_guard.main(io.StringIO(text), folder)
        finally:
            sys.stdout = old
        return code, out.getvalue()

    def test_same_key_for_same_call_and_different_for_other(self):
        a = loop_guard.call_key({"tool_name": "Bash", "tool_input": {"command": "x"}})
        self.assertEqual(a, loop_guard.call_key({"tool_name": "Bash", "tool_input": {"command": "x"}}))
        self.assertNotEqual(a, loop_guard.call_key({"tool_name": "Bash", "tool_input": {"command": "y"}}))

    def test_decide_blocks_only_above_limit(self):
        hist = []
        for _ in range(loop_guard.LIMIT):
            hist, block = loop_guard.decide(hist, "k")
            self.assertFalse(block)
        hist, block = loop_guard.decide(hist, "k")
        self.assertTrue(block)

    def test_decide_window_forgets_old_calls(self):
        hist = ["k"] * loop_guard.LIMIT + ["o"] * loop_guard.WINDOW
        _, block = loop_guard.decide(hist, "k")
        self.assertFalse(block)

    def test_varied_calls_never_block(self):
        hist = []
        for i in range(100):
            hist, block = loop_guard.decide(hist, "k%d" % i)
            self.assertFalse(block)

    def test_hook_end_to_end_denies_after_limit(self):
        with tempfile.TemporaryDirectory() as d:
            for _ in range(loop_guard.LIMIT):
                code, out = self.run_hook(d, self.payload())
                self.assertEqual((code, out), (0, ""))
            code, out = self.run_hook(d, self.payload())
            data = json.loads(out)
            self.assertEqual(data["hookSpecificOutput"]["permissionDecision"], "deny")
            self.assertEqual(data["hookSpecificOutput"]["hookEventName"], "PreToolUse")

    def test_sessions_are_separate(self):
        with tempfile.TemporaryDirectory() as d:
            for _ in range(loop_guard.LIMIT + 1):
                self.run_hook(d, self.payload(sid="a"))
            self.assertEqual(self.run_hook(d, self.payload(sid="b")), (0, ""))

    def test_corrupt_state_file_is_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "s1.json"), "w") as f:
                f.write("{not json")
            self.assertEqual(self.run_hook(d, self.payload()), (0, ""))

    def test_subprocess_run_with_cwd(self):
        with tempfile.TemporaryDirectory() as d:
            done = subprocess.run([sys.executable, os.path.join(HERE, "loop_guard.py")],
                                  input=self.payload(cwd=d), capture_output=True, text=True)
            self.assertEqual((done.returncode, done.stdout), (0, ""))
            self.assertTrue(os.path.isdir(os.path.join(d, ".loopguard")))


if __name__ == "__main__":
    unittest.main()

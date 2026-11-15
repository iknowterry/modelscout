"""The handoff gate: delegate only when the subagent is far cheaper or the job is large."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plugins" / "modelscout" / "hooks"))
import proactive_check as pc  # noqa: E402

PRICES = {"haiku": 0.5, "sonnet": 10, "opus": 20, "fable": 40, "claude-opus-5-5": 20,
          "claude-sonnet-5-5": 10, "gpt-6-luna": 2, "gpt-6-sol": 30}
PICKS = {"T1": "haiku", "T2": "sonnet", "T3": "opus", "T4": "fable (if available, else opus)"}


class Gate(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(pc, "_out_price", lambda m: PRICES.get((m or "").split(" (")[0]))
        p.start()
        self.addCleanup(p.stop)

    def test_opus_main(self):
        line = pc.handoff_line(PICKS, "claude-opus-5-5")
        self.assertIn("T1→haiku: any job", line)
        self.assertIn("T2→sonnet: LARGE jobs only", line)
        self.assertNotIn("T3→", line)  # same price: not a cost decision

    def test_fable_main_sonnet_is_cheap_enough(self):
        PRICES["claude-fable-5-2"] = 40
        line = pc.handoff_line(PICKS, "claude-fable-5-2")
        self.assertIn("T2→sonnet: any job", line)
        self.assertIn("T3→opus: LARGE jobs only", line)

    def test_sonnet_main_up_tier_is_not_gated(self):
        line = pc.handoff_line(PICKS, "claude-sonnet-5-5")
        self.assertIn("T1→haiku", line)
        self.assertNotIn("T3", line)

    def test_unknown_price_gives_general_rule(self):
        self.assertIn("about 60%", pc.handoff_line(PICKS, "mystery-model"))

    def test_other_hosts_use_ids(self):
        line = pc.handoff_line({"T1": "gpt-6-luna", "T4": "gpt-6-sol"}, "gpt-6-sol")
        self.assertIn("T1→gpt-6-luna: any job", line)


class BlockCarriesGate(unittest.TestCase):
    def test_block_has_tier_definitions_and_gate(self):
        eff = {"mode": "auto", "receipts": "always", "defaults": {}}
        with mock.patch.object(pc.prefs, "action_for", lambda t, e: "switch"):
            b = pc.build_block("add a returns module", None, eff, "claude", "claude-opus-5-5")
        self.assertIn("behaviour-preserving refactors", b)
        self.assertIn("Handoff pays", b)


if __name__ == "__main__":
    unittest.main()

"""The handoff gate: delegate only to a model at about a tenth of the main model's price or less."""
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
        self.assertIn("ALWAYS hand off T1→haiku", line)
        self.assertIn("do T2 (a sonnet subagent is ~50% of your price) yourself", line)
        self.assertNotIn("T3", line)  # same price: not a cost decision
        self.assertNotIn("LARGE", line)  # measured: large jobs don't rescue a Sonnet handoff

    def test_fable_main_only_haiku_pays(self):
        PRICES["claude-fable-5-2"] = 40
        line = pc.handoff_line(PICKS, "claude-fable-5-2")
        self.assertIn("T1→haiku", line)
        self.assertIn("do T2 (a sonnet subagent is ~25% of your price), T3 (an opus", line)

    def test_sonnet_main_up_tier_is_not_gated(self):
        line = pc.handoff_line(PICKS, "claude-sonnet-5-5")
        self.assertIn("T1→haiku", line)
        self.assertNotIn("T3", line)

    def test_unknown_price_gives_general_rule(self):
        self.assertIn("about a tenth", pc.handoff_line(PICKS, "mystery-model"))

    def test_other_hosts_use_ids(self):
        line = pc.handoff_line({"T1": "gpt-6-luna", "T4": "gpt-6-sol"}, "gpt-6-sol")
        self.assertIn("ALWAYS hand off T1→gpt-6-luna", line)

    def test_gate_makes_main_model_the_fit(self):
        picks, kept = pc.gate_picks(PICKS, "claude-opus-5-5", "opus")
        self.assertEqual(kept, ["T2"])
        self.assertTrue(picks["T2"].startswith("opus (you"))
        self.assertEqual(picks["T1"], "haiku")
        self.assertEqual(pc.gate_picks(None, "claude-opus-5-5", "opus"), (None, []))


class BlockCarriesGate(unittest.TestCase):
    def test_unknown_main_model_gets_rule_per_model(self):
        # headless `claude -p` sends no model id: the rule must still be concrete
        eff = {"mode": "auto", "receipts": "always", "defaults": {}}
        with mock.patch.object(pc.prefs, "action_for", lambda t, e: "switch"), \
                mock.patch.object(pc, "_out_price", lambda m: PRICES.get((m or "").split(" (")[0])), \
                mock.patch.object(pc, "detect_model", lambda tp: None):
            b = pc.build_block("restore docstrings", None, eff, "claude", None)
        self.assertIn("If you are Opus: ALWAYS hand off T1→haiku (~2% of your price)", b)
        self.assertIn("It overrides Best fit", b)
        self.assertNotIn("about a tenth", b)

    def test_block_has_tier_definitions_and_gate(self):
        eff = {"mode": "auto", "receipts": "always", "defaults": {}}
        with mock.patch.object(pc.prefs, "action_for", lambda t, e: "switch"):
            b = pc.build_block("add a returns module", None, eff, "claude", "claude-opus-5-5")
        self.assertIn("behaviour-preserving refactors", b)
        self.assertIn("Handoff rule", b)


if __name__ == "__main__":
    unittest.main()

"""python3 -m unittest discover tests   (no network needed)"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import calc  # noqa: E402


def row(name, provider, pin, pout, released="2026-12-01"):
    return {"id": f"{provider}/{name.lower().replace(' ', '-')}", "name": name, "provider": provider,
            "input_per_m": pin, "output_per_m": pout, "released": released}


class Cost(unittest.TestCase):
    """2,000 input and 1,500 output tokens, 100 runs, prices of 25 December 2026."""

    def check(self, pin, pout, exact, shown):
        total = calc.cost(row("X", "openai", pin, pout), 2000, 1500, 100)
        self.assertAlmostEqual(total, exact, places=9)
        self.assertEqual(calc.usd(total), shown)

    def test_gpt_6_3_astra(self):
        self.check(8, 40, 7.60, "$7.60")

    def test_claude_sonnet_5_6(self):
        self.check(2, 10, 1.90, "$1.90")

    def test_deepseek_v4_1_flash(self):
        self.check(0.02, 0.10, 0.019, "$0.02")

    def test_below_a_cent(self):
        self.assertEqual(calc.usd(0.00019), "less than $0.01")
        self.assertEqual(calc.usd(0), "$0.00")


class Pick(unittest.TestCase):
    rows = [row("GPT-6.2 Cyber", "openai", 40, 200, "2026-12-21"), row("GPT-6.3 Astra", "openai", 8, 40, "2026-12-11"),
            row("Claude Opus 5.6", "anthropic", 4, 20, "2026-12-21"), row("Claude Sonnet 5.6", "anthropic", 2, 10, "2026-12-21")]

    def names(self, wanted):
        found, missing = calc.pick(self.rows, wanted)
        return [r["name"] for r in found], missing

    def test_default_skips_special_models_and_takes_the_cheaper_twin(self):
        self.assertEqual(self.names(None), (["GPT-6.3 Astra", "Claude Sonnet 5.6"], []))

    def test_family_name_part_of_a_name_and_unknown(self):
        self.assertEqual(self.names(["claude", "opus 5.6", "nosuch"]), (["Claude Sonnet 5.6", "Claude Opus 5.6"], ["nosuch"]))


class Clean(unittest.TestCase):
    def test_keeps_priced_text_models_of_main_providers(self):
        m = lambda i, p="0.000002", out=("text",): {"id": i, "name": "Lab: " + i, "created": 1766600000, "pricing": {"prompt": p, "completion": p},
                                                    "architecture": {"output_modalities": list(out)}}
        got = calc.clean([m("openai/a"), m("openai/a:batch"), m("openai/free", "0"), m("google/pic", out=("image", "text")), m("tiny/b")])
        self.assertEqual([r["id"] for r in got], ["openai/a"])
        self.assertEqual(got[0]["output_per_m"], 2.0)


class Save(unittest.TestCase):
    """The saved copy is replaced only by a full live answer."""
    full = [row(f"{p} {i}", p, 1, 2) for p in calc.DEFAULT for i in range(5)]

    def run_save(self, rows, kind):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "prices.json"
            f.write_text(json.dumps({"updated": "2026-12-25", "rows": self.full}))
            with mock.patch.object(calc, "load", return_value=(rows, "2026-12-26", kind)):
                try:
                    calc.save_prices(f)
                except SystemExit:
                    pass
            return json.loads(f.read_text())["updated"]

    def test_full_answer_is_saved(self):
        self.assertEqual(self.run_save(self.full, "live"), "2026-12-26")

    def test_closed_network_and_cut_answer_are_not(self):
        self.assertEqual(self.run_save(self.full, "saved"), "2026-12-25")
        self.assertEqual(self.run_save(self.full[:5], "live"), "2026-12-25")


if __name__ == "__main__":
    unittest.main()

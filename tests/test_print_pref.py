"""打印取向（速度优先 / 平衡 / 精细优先）。

粉丝反馈原话：「有些东西不需要那么精密，只需要速度」。
取向不是模式：模式回答「这一件该怎么打」，取向回答「速度和精度换哪一头」。

运行：
    python -m pytest tests/test_print_pref.py -q
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import rules_engine, threemf  # noqa: E402

RULES = ROOT / "rules" / "BambuRules.json"
from tests._sample import PROJ  # noqa: E402  (环境变量 BST_PROJECT 可覆盖)


class TestPrefRules(unittest.TestCase):
    """规则库本身：三档都在，且速度档只放宽不收紧。"""

    @classmethod
    def setUpClass(cls):
        cls.engine = rules_engine.build_engine(str(RULES))

    def test_three_options(self):
        node = self.engine.rules.get("print_pref") or {}
        for key in ("speed", "balanced", "quality"):
            self.assertIn(key, node)
            self.assertIn("label", node[key])
        self.assertEqual(node["balanced"]["ops"], {})

    def test_speed_never_slows_things_down(self):
        """速度档里不许出现小于 1 的 mul（除了刻意减料的密度/壳层）。"""
        node = self.engine.rules["print_pref"]["speed"]["ops"]
        for key, op in node.items():
            if "mul" not in op:
                continue
            if key in ("sparse_infill_density", "top_shell_layers", "bottom_shell_layers"):
                self.assertLess(float(op["mul"]), 1.0, key)
            else:
                self.assertGreaterEqual(float(op["mul"]), 1.0, key)


@unittest.skipUnless(PROJ.exists(), "缺少样例工程")
class TestPrefEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = rules_engine.build_engine(str(RULES))
        cls.settings = threemf.ThreeMfProject.load(PROJ).settings

    def _run(self, **kw):
        return self.engine.optimize(
            self.settings, printer_key="P2S", filament_key="PLA", nozzle=0.4,
            mode_key=kw.pop("mode_key", "balanced"), **kw)

    def test_balanced_is_the_default(self):
        a = self._run()
        b = self._run(print_pref="balanced")
        self.assertEqual(a.write_values, b.write_values)
        self.assertEqual(a.print_pref, "balanced")

    def test_speed_raises_layer_and_cuts_fill(self):
        base = self._run()
        fast = self._run(print_pref="speed")
        self.assertEqual(fast.print_pref, "speed")
        self.assertGreater(float(fast.values["layer_height"]),
                           float(base.values["layer_height"]))
        self.assertLess(float(fast.values["sparse_infill_density"]),
                        float(base.values["sparse_infill_density"]))
        self.assertEqual(fast.values["sparse_infill_pattern"], "grid")

    def test_quality_lowers_layer(self):
        base = self._run()
        fine = self._run(print_pref="quality")
        self.assertLess(float(fine.values["layer_height"]),
                        float(base.values["layer_height"]))
        self.assertEqual(fine.values["sparse_infill_pattern"], "gyroid")

    def test_speed_keeps_precision_when_mode_is_fine(self):
        """精细模式 + 速度优先：层高按模式走，只提速（不为了快牺牲精度）。"""
        fine = self._run(mode_key="fine")
        both = self._run(mode_key="fine", print_pref="speed")
        self.assertAlmostEqual(float(both.values["layer_height"]),
                               float(fine.values["layer_height"]), places=3)
        self.assertTrue(any("只提速" in n for n in both.notes))

    def test_unknown_pref_falls_back(self):
        res = self._run(print_pref="turbo")
        self.assertEqual(res.print_pref, "balanced")
        self.assertTrue(any("未知打印取向" in w for w in res.warnings))

    def test_pref_touches_speed_only(self):
        """取向不动材料温度：板温与喷嘴温度一列都不能变。"""
        fast = self._run(print_pref="speed")
        for key in list(fast.write_values):
            self.assertNotIn(key, ("nozzle_temperature", "textured_plate_temp",
                                   "nozzle_temperature_initial_layer"))

    def test_speed_notes_are_human(self):
        fast = self._run(print_pref="speed")
        self.assertTrue(any(n.startswith("打印取向「速度优先」") for n in fast.notes))


if __name__ == "__main__":
    unittest.main()

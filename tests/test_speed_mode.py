"""「速度优先」模式。

粉丝反馈原话：「有些东西不需要那么精密，只需要速度」。
它现在是优化模式里的一档（和强度/质量/均衡/草稿/精细/超精细并列），
不是另开一个「取向」下拉 —— 两处都能调速度，用户会混。

运行：
    python -m pytest tests/test_speed_mode.py -q
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import modes as modes_registry  # noqa: E402
from core import rules_engine, threemf  # noqa: E402

RULES = ROOT / "rules" / "BambuRules.json"
from tests._sample import PROJ  # noqa: E402  (环境变量 BST_PROJECT 可覆盖)


class TestSpeedModeRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = rules_engine.build_engine(str(RULES))

    def test_mode_exists_and_is_last_in_ui(self):
        node = self.engine.rules["modes"]
        self.assertIn("speed", node)
        self.assertEqual(node["speed"]["label"], "速度优先")
        self.assertIn("speed", modes_registry.MODE_UI_ORDER)
        self.assertIn("speed", modes_registry.MODE_HINT)

    def test_speed_never_slows_down(self):
        """速度档里除「刻意减料」的密度/壳层外，不许出现小于 1 的 mul。"""
        for key, op in self.engine.rules["modes"]["speed"]["ops"].items():
            if "mul" not in op:
                continue
            if key in ("sparse_infill_density", "top_shell_layers", "bottom_shell_layers"):
                self.assertLess(float(op["mul"]), 1.0, key)
            else:
                self.assertGreaterEqual(float(op["mul"]), 1.0, key)

    def test_speed_shares_draft_family(self):
        """与草稿同族：形状层「加厚墙层 / 提高密度」的建议会被丢掉，否则一加就白加。"""
        self.assertEqual(modes_registry.family("speed"), "draft")
        self.assertIn("speed", modes_registry.group_members("draft"))

    def test_no_time_budget_slowdown(self):
        self.assertEqual(self.engine.rules["modes"]["speed"]["time_budget_pct"], 0)


@unittest.skipUnless(PROJ.exists(), "缺少样例工程")
class TestSpeedModeEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = rules_engine.build_engine(str(RULES))
        cls.settings = threemf.ThreeMfProject.load(PROJ).settings

    def _run(self, mode_key="balanced"):
        return self.engine.optimize(
            self.settings, printer_key="P2S", filament_key="PLA", nozzle=0.4,
            mode_key=mode_key)

    def test_speed_raises_layer_and_cuts_fill(self):
        base = self._run()
        fast = self._run("speed")
        self.assertGreater(float(fast.values["layer_height"]),
                           float(base.values["layer_height"]))
        self.assertLess(float(fast.values["sparse_infill_density"]),
                        float(base.values["sparse_infill_density"]))
        self.assertEqual(fast.values["sparse_infill_pattern"], "grid")
        self.assertGreaterEqual(float(fast.values["outer_wall_speed"]),
                                float(base.values["outer_wall_speed"]))

    def test_speed_faster_than_draft_on_fill(self):
        """速度档比草稿更狠的地方：填充更少（草稿只是放大层高）。"""
        fast = self._run("speed")
        draft = self._run("draft")
        self.assertLess(float(fast.values["sparse_infill_density"]),
                        float(draft.values["sparse_infill_density"]))

    def test_speed_touches_no_temperature(self):
        fast = self._run("speed")
        for key in fast.write_values:
            self.assertNotIn(key, ("nozzle_temperature", "textured_plate_temp",
                                   "nozzle_temperature_initial_layer"))

    def test_speed_respects_flow_limit(self):
        """提速后仍要被体积流量压住：内壁速度不可能超过 21 mm³/s 允许值。"""
        fast = self._run("speed")
        self.assertLessEqual(float(fast.values["inner_wall_speed"]), 260.0)
        self.assertTrue(any("体积流量上限" in w for w in fast.warnings))

    def test_mode_label_in_result(self):
        fast = self._run("speed")
        self.assertEqual(fast.mode_label, "速度优先")


if __name__ == "__main__":
    unittest.main()

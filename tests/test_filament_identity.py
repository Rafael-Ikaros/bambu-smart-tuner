"""耗材身份：工程里的值与用户自建预设对齐、以及「Studio 会不会列出这支预设」。

对应粉丝反馈：
1. 「保存导出后用切片软件打开，耗材里的流量比例是默认的，不是我自己设置的」
2. 「用户预设竟然不见了，Studio 里没有，但咱的软件里有」
"""

from __future__ import annotations

import json
import unittest
from unittest import mock

from core import preset_diff, preset_names


class TestAlignFilamentIdentity(unittest.TestCase):
    """工程里还是通用料默认值时，用预设真值对齐；用户自己调过的值一律不碰。"""

    def _settings(self, flow: str = "1", slots: int = 3) -> dict:
        return {
            "filament_settings_id": json.dumps(["多彩屋petg"] * slots),
            "filament_flow_ratio": json.dumps([flow] * slots),
        }

    def _values(self) -> dict:
        return {
            "filament_flow_ratio": ["0.95", "0.95"],
            "filament_type": ["PETG"],
            "filament_max_volumetric_speed": ["18", "nil"],
        }

    def test_default_flow_is_replaced_by_preset_value(self):
        settings = self._settings("1")
        with mock.patch.object(preset_names, "user_preset_values", return_value=self._values()):
            notes = preset_diff.align_filament_identity(settings, "多彩屋petg")
        self.assertTrue(notes, "默认值 1.0 应该被对齐成预设里的 0.95")
        self.assertEqual(json.loads(settings["filament_flow_ratio"]),
                         ["0.95", "0.95", "0.95"])
        self.assertTrue(any("filament_flow_ratio" in n for n in notes))

    def test_users_own_value_is_not_touched(self):
        settings = self._settings("0.93")
        with mock.patch.object(preset_names, "user_preset_values", return_value=self._values()):
            notes = preset_diff.align_filament_identity(settings, "多彩屋petg")
        self.assertFalse(any("filament_flow_ratio" in n for n in notes),
                         "用户自己调过的 0.93 不该被预设的 0.95 盖掉")
        self.assertEqual(json.loads(settings["filament_flow_ratio"]), ["0.93"] * 3)

    def test_missing_key_is_added_with_all_slots(self):
        settings = {"filament_settings_id": json.dumps(["多彩屋petg"] * 3)}
        with mock.patch.object(preset_names, "user_preset_values", return_value=self._values()):
            preset_diff.align_filament_identity(settings, "多彩屋petg")
        self.assertEqual(json.loads(settings["filament_max_volumetric_speed"]),
                         ["18", "18", "18"])

    def test_unknown_preset_changes_nothing(self):
        settings = self._settings("1")
        with mock.patch.object(preset_names, "user_preset_values", return_value={}):
            self.assertEqual(preset_diff.align_filament_identity(settings, "别人的耗材"), [])
        self.assertEqual(json.loads(settings["filament_flow_ratio"]), ["1"] * 3)

    def test_generic_preset_cached_value_is_replaced(self):
        """反馈原话那种情况：工程里留着通用料的 0.98，用户预设是 0.93。"""
        settings = self._settings("0.98")
        settings["default_filament_profile"] = json.dumps(["Generic PLA @BBL P2S"])
        base = {"filament_flow_ratio": ["0.98"]}
        user = {"filament_flow_ratio": ["0.93", "0.93"]}
        with mock.patch.object(preset_names, "user_preset_values", return_value=user),                 mock.patch.object(preset_names, "preset_values", return_value=base):
            notes = preset_diff.align_filament_identity(settings, "多彩屋petg")
        self.assertTrue(any("filament_flow_ratio" in n for n in notes),
                        "工程里是通用预设的值时也要对齐")
        self.assertEqual(json.loads(settings["filament_flow_ratio"]), ["0.93"] * 3)

    def test_user_value_equal_to_base_is_kept_when_preset_same(self):
        """工程值 = 通用值 = 预设值：谁也不用动。"""
        settings = self._settings("0.95")
        settings["default_filament_profile"] = json.dumps(["Generic PLA @BBL P2S"])
        base = {"filament_flow_ratio": ["0.98"]}
        with mock.patch.object(preset_names, "user_preset_values", return_value=self._values()),                 mock.patch.object(preset_names, "preset_values", return_value=base):
            notes = preset_diff.align_filament_identity(settings, "多彩屋petg")
        self.assertFalse(any("filament_flow_ratio" in n for n in notes))
        self.assertEqual(json.loads(settings["filament_flow_ratio"]), ["0.95"] * 3)

    def test_align_notes_land_in_apply_summary(self):
        """对齐结果要出现在「已声明预设差异」那句里，用户才看得到我们的判断。"""
        with mock.patch.object(preset_names, "user_preset_values", return_value=self._values()):
            notes = preset_diff.align_filament_identity(self._settings("1"), "多彩屋petg")
        joined = "；" + "，".join(notes)
        self.assertIn("对齐成预设真值", joined)


class TestCompatProblem(unittest.TestCase):
    """「咱软件里有、Studio 里没有」= 那支预设不认当前机器。"""

    def setUp(self):
        data = preset_names.index()
        if not (data.get("process") or []):
            self.skipTest("本机没装 Bambu Studio 预设，跳过")

    def test_process_preset_not_listed_for_other_machine(self):
        problem = preset_names.compat_problem(
            "0.20mm Standard @BBL X1C", "Bambu Lab P2S 0.4 nozzle", "process")
        self.assertTrue(problem, "X1C 的工艺预设不该被认为支持 P2S")
        self.assertIn("0.4 nozzle", problem)

    def test_unknown_name_is_silent(self):
        self.assertEqual(preset_names.compat_problem("", "Bambu Lab P2S 0.4 nozzle"), "")
        self.assertEqual(preset_names.compat_problem("不存在的预设名", ""), "")


if __name__ == "__main__":       # pragma: no cover
    unittest.main()

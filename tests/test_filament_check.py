"""耗材页自检：工程里写的值 vs 本机预设里的值，判 Studio 打开后会显示什么。

三条粉丝反馈都落在这一层：
1. 「流量比例是默认的」——若本机找不到那支预设，Studio 直接按通用料显示，且不弹窗；
2. 「点了保存，耗材数据没有修改」——弹窗里点反了方向；
3. 「预设竟然不见了」——名字在、预设文件不在。
"""

from __future__ import annotations

import json
import unittest
from unittest import mock

from core import filament_check, preset_names


def _settings(flow: str = "0.95", name: str = "多彩屋petg") -> dict:
    return {
        "filament_settings_id": json.dumps([name]),
        "filament_flow_ratio": json.dumps([flow]),
        "nozzle_temperature": json.dumps(["250"]),
    }


USER_VALUES = {
    "filament_flow_ratio": ["0.95", "0.95"],
    "nozzle_temperature": ["250"],
}


class TestDiagnose(unittest.TestCase):
    def test_values_match_means_no_dialog(self):
        with mock.patch.object(preset_names, "is_user_preset", return_value=True), \
                mock.patch.object(preset_names, "user_preset_values", return_value=USER_VALUES):
            lines = filament_check.diagnose(_settings("0.95"))
        text = "\n".join(lines)
        self.assertIn("一致", text)
        self.assertIn("不会弹窗", text)

    def test_different_value_warns_about_dialog(self):
        with mock.patch.object(preset_names, "is_user_preset", return_value=True), \
                mock.patch.object(preset_names, "user_preset_values", return_value=USER_VALUES):
            lines = filament_check.diagnose(_settings("0.98"))
        text = "\n".join(lines)
        self.assertIn("不一致", text)
        self.assertIn("保存", text)
        self.assertIn("丢弃", text)

    def test_preset_missing_says_studio_falls_back(self):
        with mock.patch.object(preset_names, "is_user_preset", return_value=False), \
                mock.patch.object(preset_names, "preset_values", return_value={}):
            lines = filament_check.diagnose(_settings("0.95", "多彩屋petg 优化"))
        text = "\n".join(lines)
        self.assertIn("找不到这支预设", text)
        self.assertIn("通用耗材", text)
        self.assertIn("不会弹", text)

    def test_empty_name_is_not_judged(self):
        lines = filament_check.diagnose({"filament_settings_id": json.dumps([])})
        self.assertTrue(lines and "没写耗材预设名" in lines[0])

    def test_applied_note_is_one_line(self):
        with mock.patch.object(preset_names, "is_user_preset", return_value=False), \
                mock.patch.object(preset_names, "preset_values", return_value={}):
            note = filament_check.applied_note(_settings("0.95", "找不到的料"))
        self.assertIn("通用耗材", note)
        self.assertNotIn("\n", note)


if __name__ == "__main__":
    unittest.main()

"""Offline examples and failure cases. Run python -B tools/test_trace_order.py."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from trace_order import distinct, trace


def model(name):
    folder = Path(__file__).resolve().parents[1] / "notes/tasks/expert-research"
    return json.loads((folder / f"{name}.json").read_text("utf-8-sig"), object_pairs_hook=distinct)


def single(target, count=1):
    return [{"check": target, "count": count}]


class OrderTest(unittest.TestCase):
    def check_counts(self, values, **expected):
        self.assertEqual({k: values[k] for k in expected}, expected)

    def test_stage_and_product_have_different_needs(self):
        age = model("sevtech")
        raw, runs, _, stock, _ = trace(age, age["plans"]["age"])
        self.check_counts(raw, LP=29000, PE=2000, 海蓝宝石=8, 黑石英=3, 石头=70, 珊瑚珍珠=2, 恶魔意志=2)
        self.check_counts(runs, 祭坛=1, 空白石板=18, 空白符文=8, 强化石板=2, 木轴=3, 桑树皮=16, 和纸=4)
        self.check_counts(stock, 工作台=0, 手册=1, 星辉台=1)
        raw, *_ = trace(age, single("星辉台"))
        self.check_counts(raw, LP=24000, PE=1000, 海蓝宝石=4)

    def test_skip_tools_for_existing_materials(self):
        age = model("sevtech")
        raw, *_ = trace(age, single("强化石板", 2), {"祭坛": 1, "二阶符文圈": 1, "献祭刀": 1})
        self.assertEqual(raw, {"石头": 2, "LP": 6000})
        _, runs, *_ = trace(age, age["plans"]["age"], {"桑树皮": 16})
        self.check_counts(runs, 水力锯组=0, 湿树皮=16)

    def test_batch_rounding(self):
        dj = model("dj2")
        for item, count in zip(("1k", "4k", "16k", "64k"), (1, 5, 21, 85)):
            self.assertEqual(trace(dj, single(item))[1]["处理器"], count)
        for n in range(1, 101):
            raw, runs, _, stock, _ = trace(dj, single("64k", n))
            alloy = (105 * n + 1) // 2
            self.check_counts(runs, 处理器=85*n, 印刷电路=85*n, 印刷硅=85*n, Osglolapis=alloy, RF粉=(85*n+1)//2)
            self.check_counts(raw, 赛特斯=256*n, 青金石=320*n+alloy)
            self.check_counts(stock, Osglolapis=n % 2, RF粉=n % 2)

    def test_reward_timing_and_next_order(self):
        dj = model("dj2")
        for plan, alloy, platinum in (("first", 33, 81), ("platinum", 45, 69)):
            raw, runs, _, stock, log = trace(dj, dj["plans"][plan])
            self.check_counts(raw, 铂=platinum, 锇锭=alloy, 青金石=365, 热传导棒耐久=35)
            self.check_counts(runs, 处理器=85, 秘银=81, Mana粉=77, RF粉=35, Osglolapis=45, Osgloglas=alloy)
            self.check_counts(stock, RF粉=1, Osglolapis=1, 处理器=12)
            increments = [(b["秘银"], b["处理器"], b["Mana粉"]) for _, _, _, b, _ in log[-3:]]
            self.assertEqual(increments, [(1, 4, 0), (12, 16, 9), (64, 64, 64)])
            # Keep the first component. The stock goal is now two.
            raw, runs, *_ = trace(dj, single("64k", 2), stock)
            self.check_counts(runs, 处理器=73, RF粉=36, Osglolapis=46)
            self.check_counts(raw, 青金石=366)

    def test_reject_invalid_inputs(self):
        dj = model("dj2")
        with self.assertRaises(ValueError):
            distinct([("a", 2), ("a", 3)])
        for steps, stock in [(single("64k", 0), {}), (single("1k"), {"unknown": 1}),
                             ([], {}), ([{"check": "1k", "reward": {"unknown": 1}}], {})]:
            with self.assertRaises(ValueError):
                trace(dj, steps, stock)
        for rule in [{"in": {"64k": 2}}, {"in": {"1k": -2}}, {"in": {"unknown": 1}},
                     {"out": 0, "in": {"1k": 1}}, {"keep": {"1k": 1}}, {"input": {"1k": 1}}]:
            bad = deepcopy(dj)
            bad["recipes"]["64k"] = rule
            with self.assertRaises(ValueError):
                trace(bad, single("64k"))


if __name__ == "__main__":
    unittest.main()

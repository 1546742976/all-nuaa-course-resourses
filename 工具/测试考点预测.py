"""运行 python 工具/测试考点预测.py。只用虚拟题组检验概率和分值。"""
import unittest

from 考点预测 import forecast, GROUP_HEADER, PAPER_HEADER, RULE_HEADER, TOPIC_HEADER


def point(key, chapter="甲", score=(1, 0, 0, 0)):
    return dict(key="K-" + str(key), chapter=chapter, score=score)


def table(header, *rows):
    return "\n".join("| " + row.replace("|", " | ") + " |"
                     for row in (header, "|".join(["---"] * len(header.split("|"))), *rows))


class TestForecast(unittest.TestCase):
    def test_two_chances_and_partial_budget(self):
        text = table(GROUP_HEADER, "短题|独立两次|2|10%|等权|1、2", "综合|待定|1|90%|等权|待分配")
        data = forecast(text, [point(1), point(2), point(3, score=None)])
        self.assertEqual([p["probability"] for p in data["points"]], [750, 750, None])
        self.assertEqual([p["scoreShare"] for p in data["points"]], [50, 50, None])
        self.assertEqual(data["unassigned"], 900)
        self.assertEqual(data["chapters"][0]["probability"], 1000)

    def test_same_probability_different_marks(self):
        text = table(GROUP_HEADER, "甲|必答小题|2|6%|课堂|1", "乙|必答大题|1|94%|课堂|2")
        data = forecast(text, [point(1), point(2)])
        self.assertEqual([p["probability"] for p in data["points"]], [1000, 1000])
        self.assertEqual([p["scoreShare"] for p in data["points"]], [60, 940])

    def test_joint_topics_and_exclusive_choices(self):
        text = table(GROUP_HEADER, "甲|三选一|1|100%|等权|1+2、1+3、1+4")
        text += "\n\n" + table(TOPIC_HEADER, "1|1", "2|2+3+4")
        data = forecast(text, [point(i) for i in range(1, 5)], [point(1), point(2)])
        self.assertEqual([p["probability"] for p in data["points"]], [1000,333,333,333])
        self.assertEqual([p["probability"] for p in data["topics"]["points"]], [1000,1000])
        self.assertEqual([p["scoreShare"] for p in data["topics"]["points"]], [500,500])

    def test_historical_paper_is_counted_once(self):
        text = table(GROUP_HEADER, "甲|二选一|1|100%|等权|1、2")
        text += "\n\n**历史卷权重**　50%\n\n" + table(PAPER_HEADER, "甲年|是|20:1、80:1", "乙年|否|100:2")
        data = forecast(text, [point(1), point(2)])
        self.assertEqual([p["pastHits"] for p in data["points"]], [1,0])
        self.assertEqual([p["probability"] for p in data["points"]], [750,250])
        self.assertEqual([p["scoreShare"] for p in data["points"]], [750,250])

    def test_invalid_candidates_and_budget(self):
        for example in ("甲|题|1|99%|等权|1", "甲|题|1|100%|等权|1+1", "甲|题|1|100%|等权|1、2"):
            with self.subTest(row=example), self.assertRaises(ValueError):
                forecast(table(GROUP_HEADER, example), [point(1), point(2, score=None)])

    def test_explicit_topics_cannot_drop_out(self):
        statements = table(RULE_HEADER, "明确考查|1+2|F09 12:04|一道综合题涉及两项")
        text = table(GROUP_HEADER, "甲|综合|1|100%|等权|1+2、1+2+3")
        data = forecast(text + "\n\n" + statements, [point(i) for i in (1, 2, 3)])
        self.assertEqual(data["model"]["rules"][0]["keys"], ["K-1", "K-2"])
        self.assertEqual([p["probability"] for p in data["points"]], [1000, 1000, 500])
        with self.assertRaisesRegex(ValueError, "漏考"):
            forecast(text.replace("1+2+3", "1+3") + "\n\n" + statements,
                     [point(i) for i in (1, 2, 3)])

    def test_required_union_not_each_choice(self):
        text = table(GROUP_HEADER, "甲|任选|1|100%|等权|1+2、1+3、1+4")
        text += "\n\n" + table(RULE_HEADER, "至少一项|2+3+4|F01 04:15|三个接法中取一种")
        data = forecast(text, [point(i) for i in range(1, 5)])
        self.assertEqual(data["points"][1]["probability"], 333)
        with self.assertRaisesRegex(ValueError, "漏考"):
            forecast(text.replace("2+3+4", "2+3"), [point(i) for i in range(1, 5)])

    def test_excluded_and_unverified_differ(self):
        text = table(GROUP_HEADER, "甲|填空|1|100%|等权|1")
        text += "\n\n" + table(RULE_HEADER, "明确排除|2|F41 21:31|本次不考")
        excluded = dict(point(2, score=None), state="范围外")
        data = forecast(text, [point(1), excluded])
        self.assertIsNone(data["points"][1]["probability"])
        with self.assertRaisesRegex(ValueError, "未按课堂说明排除"):
            forecast(text, [point(1), dict(excluded, state="待估")])
        with self.assertRaises(ValueError):
            forecast(text.replace("21:31", "21:61"), [point(1), excluded])

    def test_conflicting_old_paper(self):
        text = table(GROUP_HEADER, "甲|新题型|1|100%|等权|1+2")
        text += "\n\n**历史卷权重**　25%\n\n" + table(PAPER_HEADER, "甲年|是|100:1")
        text += "\n\n" + table(RULE_HEADER, "明确考查|2|F10 00:10|本次新增")
        with self.assertRaisesRegex(ValueError, "历史混合"):
            forecast(text, [point(1), point(2)])

    def test_no_exam(self):
        data = forecast("", [point(1, score=None)])
        self.assertIsNone(data["unassigned"])
        self.assertIsNone(data["points"][0]["probability"])
        self.assertIsNone(data["points"][0]["scoreShare"])
        self.assertNotIn("model", data)


if __name__ == "__main__":
    unittest.main()

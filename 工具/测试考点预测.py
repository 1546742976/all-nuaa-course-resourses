"""运行 python 工具/测试考点预测.py。只用虚拟题组检验概率和分值。"""
import unittest

from 考点预测 import forecast, GROUP_HEADER, PAPER_HEADER, TOPIC_HEADER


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

    def test_no_exam(self):
        data = forecast("", [point(1, score=None)])
        self.assertIsNone(data["unassigned"])
        self.assertIsNone(data["points"][0]["probability"])
        self.assertIsNone(data["points"][0]["scoreShare"])
        self.assertNotIn("model", data)


if __name__ == "__main__":
    unittest.main()

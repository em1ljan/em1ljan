import unittest
from procurement import compare
from server import request_slots


class Rules(unittest.TestCase):
    def test_deadline(self):
        self.assertEqual(compare(100, 3)["best"]["name"], "Север")
        self.assertEqual(compare(100, 5)["best"]["name"], "Вектор")
        self.assertEqual(compare(100, 1)["best"]["name"], "Маяк")

    def test_approval(self):
        self.assertEqual(compare(100, 3)["approver"], "руководитель отдела")
        self.assertEqual(compare(200, 5)["approver"], "директор")
        self.assertEqual(compare(100, 3)["best"]["total"], 47800)

    def test_bad_input(self):
        for q, d in [(0, 2), (10001, 3), (1, -2), (True, 1), (1, 31), (1.5, 3)]:
            with self.assertRaises(ValueError):
                compare(q, d)

    def test_slots(self):
        self.assertEqual(request_slots("Нужно 100 коробок за 3 дня"), (100, 3))
        self.assertIsNone(request_slots("Нужно 100 коробок"))
        self.assertIsNone(request_slots("Нужно -10 коробок за 3 дня"))
        self.assertIsNone(request_slots("100 или 200 коробок за 3 дня"))


if __name__ == "__main__":
    unittest.main()

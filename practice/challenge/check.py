"""Run in this directory using Python 3.10+."""
import sys
import unittest
if sys.argv[1:] == ["--answer"]:
    import answer as solution
elif sys.argv[1:]:
    raise SystemExit("Usage: python check.py [--answer]")
else:
    import work as solution


from copy import deepcopy
from functools import reduce
from itertools import permutations


class Average(unittest.TestCase):
    records = [
        ("a",200,100), ("a",200,100), ("a",200,700),
        ("a",404,3000), ("b",200,0), ("b",200,5), ("x",503,9)
    ]

    def verify(self, partitions):
        combined = reduce(solution.combine, map(solution.partial, partitions), {})
        self.assertEqual(solution.finish(combined), {"a":300, "b":2.5})

    def test_one_partition(self):
        self.verify([self.records])

    def test_unequal_partitions(self):
        self.verify([self.records[:2], [], self.records[2:]])

    def test_reordered_partitions(self):
        parts = [self.records[i::3] for i in range(3)]
        for order in permutations(parts):
            self.verify(order)

    def test_tree_and_input_reuse(self):
        a, b, c = [solution.partial([self.records[i]]) for i in range(3)]
        before = deepcopy((a, b, c))
        m = solution.combine
        self.assertEqual(solution.finish(m(m(a,b),c)), {"a":300})
        self.assertEqual(solution.finish(m(a,m(b,c))), {"a":300})
        self.assertEqual((a,b,c), before)

    def test_no_successes(self):
        self.assertEqual(solution.finish(solution.partial([("x",404,500)])), {})


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=2)

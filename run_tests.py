"""Run both suites and return a nonzero exit code on failure."""

import unittest
from tests import test_entities, test_functionality


def main():
    suite = unittest.TestSuite()
    for module in (test_entities, test_functionality):
        suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())

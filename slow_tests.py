"""Find the slow tests. Usage: python slow_tests.py [top]"""
import os
import sys
import time
import unittest

os.environ.setdefault("AGENCY_OFFLINE", "1")
os.environ.setdefault("NO_COLOR", "1")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


class Timer(unittest.TextTestResult):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.times = []
        self._t0 = None

    def startTest(self, test):
        self._t0 = time.time()
        super().startTest(test)

    def stopTest(self, test):
        self.times.append((time.time() - self._t0, str(test)))
        super().stopTest(test)


def main():
    top = int(sys.argv[1]) if len(sys.argv) > 1 else 15
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=os.path.join(HERE, "tests"), top_level_dir=HERE)
    started = time.time()
    runner = unittest.TextTestRunner(verbosity=0, resultclass=Timer)
    result = runner.run(suite)
    total = time.time() - started
    print("\n===== total %.1fs | ran %d | failures=%d errors=%d" % (
        total, result.testsRun, len(result.failures), len(result.errors)))
    print("===== slowest %d:" % top)
    for secs, name in sorted(result.times, reverse=True)[:top]:
        print("%8.2fs  %s" % (secs, name))
    if result.failures:
        print("\n===== failures:")
        for test, _tb in result.failures:
            print("  ", test)
    if result.errors:
        print("\n===== errors:")
        for test, _tb in result.errors:
            print("  ", test)


if __name__ == "__main__":
    main()

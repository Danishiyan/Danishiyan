"""Runs all test cases: future updates, typical mistakes, the robot's morning, and the tools.

    python3 profile-studio/tests.py              all of them, in one or two minutes
    python3 profile-studio/tests.py robot page   only cases/test_robot.py and cases/test_page.py
    python3 profile-studio/tests.py --list       what is tested, in words

A case that needs Pillow, Chrome or git is skipped on a computer without it.
"""
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = HERE / "cases"


def load(names):
    """The test cases of these files as {name: suite}."""
    known = sorted(f.stem.removeprefix("test_") for f in CASES.glob("test_*.py"))
    wrong = [name for name in names if name not in known]
    if wrong:
        sys.exit(f"There are no test cases called {', '.join(wrong)}. Choose from: {', '.join(known)}.")
    sys.path[:0] = [str(HERE), str(CASES)]
    return {name: unittest.defaultTestLoader.loadTestsFromName(f"test_{name}") for name in names or known}


def each(suite):
    for test in suite:
        yield from each(test) if isinstance(test, unittest.TestSuite) else (test,)


def area(test):
    """The file that a result belongs to, also when the file or its first step already failed."""
    return re.search(r"\btest_(\w+)", getattr(test, "test_case", test).id())[1]


def show(suites):
    """The list in words: "test_a_new_photo" reads "a new photo"."""
    for name, suite in suites.items():
        print(f"\n{name}: {sys.modules[f'test_{name}'].__doc__.strip()}")
        last = ""
        for test in each(suite):
            group, case = type(test).__name__, test._testMethodName
            if group != last:
                print(f"  {group}")
                last = group
            print(f"    - {case.removeprefix('test_').replace('_', ' ')}")


def main(words):
    suites = load([w for w in words if not w.startswith("--")])
    if "--list" in words:
        return show(suites)
    count = {name: suite.countTestCases() for name, suite in suites.items()}
    result = unittest.TextTestRunner(verbosity=1).run(unittest.TestSuite(suites.values()))
    wrong = Counter(area(test) for test in dict.fromkeys(getattr(t, "test_case", t) for t, _ in result.failures + result.errors))
    skipped = Counter(area(test) for test, _ in result.skipped)
    print()
    for name, number in count.items():
        bad, left = wrong[name], skipped[name]
        print(f"{name:10}{number:4} test cases   {f'{bad} failed' if bad else f'{number - left} passed, {left} skipped' if left else 'all passed'}")
    every, bad, left = sum(count.values()), sum(wrong.values()), sum(skipped.values())
    if bad:
        print(f"\n{bad} of {every} test cases FAILED. The reasons stand above.")
    elif left:
        print(f"\n{every - left} of {every} test cases passed. The others were skipped on this computer: {', '.join(sorted({why for _, why in result.skipped}))}.")
    else:
        print(f"\nAll {every} test cases passed.")
    sys.exit(not result.wasSuccessful())


if __name__ == "__main__":
    main(sys.argv[1:])

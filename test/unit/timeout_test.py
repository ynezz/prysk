"""Unit tests for timeout functionality"""
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from conftest import (
    create_directory,
    create_file,
)

from prysk.process import (
    PIPE,
    STDOUT,
    TIMEOUT_EXPIRED,
    execute,
)
from prysk.test import (
    TimeoutTracker,
    runtests,
)
from prysk.test import test as run_test
from prysk.xunit import runxunit


class TestTimeoutTracker:
    """Test TimeoutTracker class functionality"""

    def test_timeout_tracker_initialization(self):
        """Test that TimeoutTracker initializes with correct end_time"""
        timeout_duration = 5.0
        start_time = time.time()
        tracker = TimeoutTracker(timeout_duration)
        end_time = tracker.end_time

        # end_time should be approximately start_time + timeout_duration
        # so allow small tolerance for execution time
        assert abs(end_time - (start_time + timeout_duration)) < 0.1

    def test_end_time_property(self):
        """Test that end_time property returns the calculated end time"""
        timeout_duration = 10.0
        start_time = time.time()
        tracker = TimeoutTracker(timeout_duration)

        assert tracker.end_time > start_time
        assert tracker.end_time == tracker._end_time

    def test_remaining_decreases_over_time(self):
        """Test that remaining() decreases as time passes"""
        tracker = TimeoutTracker(1.0)

        initial_remaining = tracker.remaining()
        assert initial_remaining > 0
        assert initial_remaining <= 1.0

        time.sleep(0.1)

        later_remaining = tracker.remaining()
        assert later_remaining < initial_remaining
        assert later_remaining >= 0

    def test_remaining_with_expired_timeout(self):
        """Test that remaining() returns negative or zero for expired timeout"""
        tracker = TimeoutTracker(-1.0)  # already expired
        assert tracker.remaining() <= 0

        time.sleep(0.01)
        assert tracker.remaining() <= 0

    def test_expired_returns_false_for_future_timeout(self):
        """Test that expired() returns False when timeout is in the future"""
        tracker = TimeoutTracker(1.0)
        assert not tracker.expired()

    def test_expired_returns_true_for_past_timeout(self):
        """Test that expired() returns True when timeout has passed"""
        tracker = TimeoutTracker(-1.0)  # already expired
        assert tracker.expired()

        time.sleep(0.01)
        assert tracker.expired()

    def test_expired_becomes_true_after_timeout(self):
        """Test that expired() becomes True after timeout duration"""
        tracker = TimeoutTracker(0.1)
        assert not tracker.expired()

        time.sleep(0.15)
        assert tracker.expired()

    def test_get_test_timeout_returns_remaining_when_not_expired(self):
        """Test that get_test_timeout() returns remaining time when not expired"""
        timeout_duration = 5.0
        tracker = TimeoutTracker(timeout_duration)

        test_timeout = tracker.get_test_timeout()
        assert test_timeout is not None
        assert test_timeout > 0
        assert test_timeout <= timeout_duration

        # after some time, it should be less than the initial timeout
        time.sleep(0.1)
        later_timeout = tracker.get_test_timeout()
        assert later_timeout is not None
        assert later_timeout < test_timeout
        assert later_timeout >= 0

    def test_get_test_timeout_returns_none_when_expired(self):
        """Test that get_test_timeout() returns None when timeout has expired"""
        tracker = TimeoutTracker(-1.0)
        assert tracker.get_test_timeout() is None

        time.sleep(0.01)
        assert tracker.get_test_timeout() is None

    def test_get_test_timeout_becomes_none_after_expiration(self):
        """Test that get_test_timeout() becomes None after timeout expires"""
        tracker = TimeoutTracker(0.1)

        initial_timeout = tracker.get_test_timeout()
        assert initial_timeout is not None
        assert initial_timeout > 0

        time.sleep(0.15)
        assert tracker.get_test_timeout() is None


class TestProcessTimeout:
    """Test timeout functionality in process execution"""

    def test_execute_completes_within_timeout(self):
        """Test that fast commands complete normally with timeout"""
        output, retcode = execute(
            ["echo", "hello"], stdin=None, stdout=PIPE, stderr=STDOUT, timeout=2
        )
        assert retcode == 0
        assert b"hello" in output

    def test_execute_times_out_on_slow_command(self):
        """Test that slow commands are terminated by timeout"""
        start = time.time()
        output, retcode = execute(
            ["sleep", "2"], stdin=None, stdout=PIPE, stderr=STDOUT, timeout=1
        )
        elapsed = time.time() - start
        assert retcode == TIMEOUT_EXPIRED
        assert elapsed < 1.5  # expected to terminate well before 1.5 seconds

    def test_execute_without_timeout_waits(self):
        """Test that commands without timeout run to completion"""
        start = time.time()
        output, retcode = execute(
            ["sleep", "0.3"], stdin=None, stdout=PIPE, stderr=STDOUT, timeout=None
        )
        elapsed = time.time() - start
        assert retcode == 0
        assert elapsed >= 0.3


class TestTestTimeout:
    """Test timeout functionality in test execution"""

    def test_test_completes_within_timeout(self):
        """Test that fast tests complete normally with timeout"""
        refout, postout, diff = run_test(b'  $ echo "hello"\n  hello\n', timeout=2)
        assert postout is not None
        assert postout != "interrupted"
        assert not list(diff)

    def test_test_times_out_on_slow_test(self):
        """Test that slow tests are interrupted by timeout"""
        refout, postout, diff = run_test(
            b'  $ sleep 2\n  $ echo "done"\n  done\n', timeout=1
        )
        assert postout == "interrupted"
        assert not list(diff)

    def test_test_without_timeout_completes(self):
        """Test that tests without timeout run normally"""
        refout, postout, diff = run_test(
            b'  $ sleep 0.3\n  $ echo "done"\n  done\n', timeout=None
        )
        assert postout is not None
        assert postout != "interrupted"


class TestRuntestsTimeout:
    """Test timeout functionality in test discovery and execution"""

    def test_runtests_with_timeout_tracker(self, tmp_path):
        """Test that runtests respects timeout tracker"""
        test_file = create_file(tmp_path, "quick.t", '  $ echo "quick"\n  quick\n')
        tmpdir = create_directory(tmp_path, "tmpdir")

        timeout_tracker = TimeoutTracker(-1)  # already expired

        tests = list(
            runtests([tmp_path], tmpdir, ["/bin/sh"], timeout_tracker=timeout_tracker)
        )

        assert len(tests) == 1
        path, test_func = tests[0]
        refout, postout, diff = test_func()
        assert postout == "interrupted"

    def test_runtests_without_timeout_tracker(self, tmp_path):
        """Test that runtests works normally without timeout tracker"""
        test_file = create_file(tmp_path, "quick.t", '  $ echo "quick"\n  quick\n')
        tmpdir = create_directory(tmp_path, "tmpdir")

        tests = list(runtests([tmp_path], tmpdir, ["/bin/sh"], timeout_tracker=None))

        assert len(tests) == 1
        path, test_func = tests[0]
        refout, postout, diff = test_func()

        assert postout != "interrupted"
        assert isinstance(postout, list)

    def test_runtests_with_future_timeout(self, tmp_path):
        """Test that runtests completes when timeout is in the future"""
        test_file = create_file(tmp_path, "quick.t", '  $ echo "quick"\n  quick\n')
        tmpdir = create_directory(tmp_path, "tmpdir")

        timeout_tracker = TimeoutTracker(2)

        tests = list(
            runtests([tmp_path], tmpdir, ["/bin/sh"], timeout_tracker=timeout_tracker)
        )

        assert len(tests) == 1
        path, test_func = tests[0]
        refout, postout, diff = test_func()

        assert postout != "interrupted"


class TestXunitTimeout:
    """Test xUnit XML output with timeout/interrupted tests"""

    def test_xunit_with_interrupted_test(self, tmp_path):
        """Test that interrupted tests generate <error> elements in xUnit XML"""
        xml_path = tmp_path / "test.xml"
        test_path = Path("interrupted_test.t")

        def mock_test():
            return ([b"test line"], "interrupted", [])

        tests = [(test_path, mock_test)]

        timeout_value = 5

        for path, wrapped_test in runxunit(tests, xml_path, timeout=timeout_value):
            wrapped_test()

        tree = ET.parse(xml_path)
        root = tree.getroot()

        testcase = root.find("testcase")
        error = testcase.find("error")
        assert error is not None
        assert error.get("type") == "Timeout"
        assert error.get("message") == "Testsuite global timeout exceeded"
        assert (
            error.text.strip()
            == f"Testsuite exceeded global timeout of {timeout_value} seconds"
        )

    def test_xunit_with_mixed_test_outcomes(self, tmp_path):
        """Test xUnit output with mix of passed, failed, skipped, and interrupted tests"""
        xml_path = tmp_path / "test.xml"

        tests = [
            (Path("passed_test.t"), lambda: ([b"test"], [b"test"], [])),
            (Path("failed_test.t"), lambda: ([b"test"], [b"wrong"], [b"diff"])),
            (Path("skipped_test.t"), lambda: ([b"test"], None, [])),
            (Path("interrupted_test.t"), lambda: ([b"test"], "interrupted", [])),
        ]

        for path, wrapped_test in runxunit(tests, xml_path, timeout=10):
            wrapped_test()

        tree = ET.parse(xml_path)
        root = tree.getroot()

        assert root.tag == "testsuite"
        assert root.get("tests") == "4"
        assert root.get("errors") == "1"
        assert root.get("failures") == "1"
        assert root.get("skipped") == "1"

        testcases = root.findall("testcase")
        assert len(testcases) == 4

        passed = [tc for tc in testcases if tc.get("name") == "passed_test.t"][0]
        assert len(list(passed)) == 0

        failed = [tc for tc in testcases if tc.get("name") == "failed_test.t"][0]
        assert failed.find("failure") is not None
        assert failed.find("error") is None

        skipped = [tc for tc in testcases if tc.get("name") == "skipped_test.t"][0]
        assert skipped.find("skipped") is not None
        assert skipped.find("error") is None

        interrupted = [
            tc for tc in testcases if tc.get("name") == "interrupted_test.t"
        ][0]
        error = interrupted.find("error")
        assert error is not None
        assert error.get("type") == "Timeout"
        assert error.get("message") == "Testsuite global timeout exceeded"
        assert error.text.strip() == "Testsuite exceeded global timeout of 10 seconds"

    def test_xunit_errors_attribute_with_multiple_interruptions(self, tmp_path):
        """Test that errors attribute correctly counts multiple interrupted tests"""
        xml_path = tmp_path / "test.xml"

        tests = [
            (Path("interrupted1.t"), lambda: ([b"test"], "interrupted", [])),
            (Path("interrupted2.t"), lambda: ([b"test"], "interrupted", [])),
            (Path("interrupted3.t"), lambda: ([b"test"], "interrupted", [])),
        ]

        for path, wrapped_test in runxunit(tests, xml_path, timeout=5):
            wrapped_test()

        tree = ET.parse(xml_path)
        root = tree.getroot()

        assert root.get("tests") == "3"
        assert root.get("errors") == "3"
        assert root.get("failures") == "0"
        assert root.get("skipped") == "0"

        testcases = root.findall("testcase")
        assert len(testcases) == 3

        for testcase in testcases:
            error = testcase.find("error")
            assert error is not None
            assert error.get("type") == "Timeout"
            assert error.get("message") == "Testsuite global timeout exceeded"
            assert (
                error.text.strip() == "Testsuite exceeded global timeout of 5 seconds"
            )

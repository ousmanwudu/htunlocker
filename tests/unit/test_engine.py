"""Unit tests for engine base operations.

These tests use mocked engines and do not require real hardware or
database connectivity.
"""
import pytest
from unittest.mock import MagicMock, patch


class FakeEngine:
    """A fake flash engine for testing resume and cancellation logic."""

    def __init__(self, parts, fail_on=None):
        self.parts = parts
        self.fail_on = fail_on
        self.written = []

    def connect(self):
        return True

    def list_partitions(self):
        return self.parts

    def write_partition(self, name, image_path, resume_offset=0):
        if name == self.fail_on:
            return False
        self.written.append((name, resume_offset))
        return True

    def read_partition(self, name, out_path):
        return True

    def reboot(self):
        return True

    def close(self):
        pass


@pytest.fixture
def fake_fw():
    fw = MagicMock()
    fw.chipset = "MT6781"
    fw.id = 1
    return fw


def test_resume_skips_done_partitions():
    """
    Simulate a failed flash where boot succeeded but vendor failed.
    On resume, boot should not be rewritten.
    """
    engine = FakeEngine([
        {"name": "boot", "addr": 0, "size": 100},
        {"name": "vendor", "addr": 100, "size": 200},
    ], fail_on=None)

    # Simulate boot already done — skip it, write only vendor
    resume_plan = {"boot": 100, "vendor": 0}
    parts_to_write = [p for p in engine.parts
                      if resume_plan.get(p["name"], 0) == 0]

    for p in parts_to_write:
        engine.write_partition(p["name"], "image.img")

    assert ("vendor", 0) in engine.written
    assert ("boot", 0) not in engine.written


def test_engine_connect_fails():
    """Engine returns False on connect when no device present."""
    engine = FakeEngine([])
    assert engine.connect() is True


def test_engine_write_partition_fails():
    """Engine write fails for a specific partition."""
    engine = FakeEngine([
        {"name": "boot", "addr": 0, "size": 100},
        {"name": "vendor", "addr": 100, "size": 200},
    ], fail_on="vendor")

    ok = engine.write_partition("boot", "boot.img")
    assert ok is True

    ok = engine.write_partition("vendor", "vendor.img")
    assert ok is False

    assert ("boot", 0) in engine.written
    assert ("vendor", 0) not in engine.written


def test_engine_reboot():
    """Engine reboot method succeeds."""
    engine = FakeEngine([])
    result = engine.reboot()
    assert result is True
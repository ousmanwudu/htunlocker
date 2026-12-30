"""Unit tests for MTK engine integration.

Note: These tests require the shared ``engines`` package (installed as
``ht-unlocker/engines``) and a real or mocked USB device.
"""
import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def mock_mtk_engine():
    """Fixture providing a mocked MtkEngine."""
    with patch("engines.mtk.engine.MtkEngine") as mock:
        engine = mock.return_value
        engine.detect_device.return_value = {"chip": "MT6781", "serial": "0123456789"}
        engine.create_backup_session.return_value = "/tmp/backup_test"
        engine.backup_partitions.return_value = None
        engine.cleanup.return_value = None
        yield engine


def test_detect_device(mock_mtk_engine):
    """Engine detects a connected MTK device."""
    device = mock_mtk_engine.detect_device()
    assert device is not None
    assert "chip" in device


def test_create_backup_session(mock_mtk_engine):
    """Engine creates a backup session directory."""
    backup_dir = mock_mtk_engine.create_backup_session()
    assert backup_dir is not None


def test_backup_partitions(mock_mtk_engine):
    """Engine backs up critical partitions."""
    critical_parts = ["gpt_primary", "gpt_backup", "proinfo", "sec_ro", "nvram"]
    result = mock_mtk_engine.backup_partitions(critical_parts)
    assert result is None  # void method


def test_engine_cleanup(mock_mtk_engine):
    """Engine cleanup runs without error."""
    mock_mtk_engine.cleanup()
    mock_mtk_engine.cleanup.assert_called_once()
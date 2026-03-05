"""
Tests for hardware auto-detection.
Ensures detection runs without crash even when no hardware is present.
"""

import pytest
from hardware.detector import detect_all, detect_cameras, detect_serial_ports, detect_gpio


def test_detect_all_returns_dict():
    result = detect_all()
    assert isinstance(result, dict)
    assert "cameras" in result
    assert "serial_ports" in result
    assert "gpio_available" in result


def test_detect_cameras_returns_list():
    cameras = detect_cameras()
    assert isinstance(cameras, list)
    # Each item should have an 'index' key
    for cam in cameras:
        assert "index" in cam


def test_detect_serial_ports_returns_list():
    ports = detect_serial_ports()
    assert isinstance(ports, list)


def test_detect_gpio_returns_bool():
    result = detect_gpio()
    assert isinstance(result, bool)

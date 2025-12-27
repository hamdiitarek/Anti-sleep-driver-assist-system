"""
Drowsiness Detection System Package

A modular system for real-time drowsiness detection using computer vision
and ESP32 hardware integration.
"""

from drowsiness_detector.config import DetectionConfig
from drowsiness_detector.serial_communicator import SerialCommunicator
from drowsiness_detector.frame_processor import FrameProcessor
from drowsiness_detector.detector import DrowsinessDetector
from drowsiness_detector.alert_manager import AlertManager

__version__ = "1.0.0"
__all__ = [
    "DetectionConfig",
    "SerialCommunicator",
    "FrameProcessor",
    "DrowsinessDetector",
    "AlertManager",
]



"""
Alert management module.
Handles visual, audio, and serial alerts.
"""

import time
import platform
import subprocess
import threading
import cv2

from drowsiness_detector.config import DetectionConfig
from drowsiness_detector.serial_communicator import SerialCommunicator


class AlertManager:
    """Manages visual, audio, and serial alerts"""
    
    def __init__(self, config: DetectionConfig, serial_comm: SerialCommunicator):
        self.config = config
        self.serial_comm = serial_comm
        self.last_alert_time = 0
        self.last_serial_send_time = 0
    
    def play_alert_sound(self):
        """Play alert sound in a separate thread to avoid blocking"""
        def _play():
            try:
                system = platform.system()
                if system == "Darwin":  # macOS
                    subprocess.run(['afplay', '/System/Library/Sounds/Ping.aiff'], check=False)
                elif system == "Linux":
                    subprocess.run(['paplay', '/usr/share/sounds/freedesktop/stereo/alarm-clock-elapsed.oga'], check=False)
                else:  # Windows
                    import winsound
                    winsound.Beep(1000, 500)  # Frequency 1000Hz, Duration 500ms
            except Exception as e:
                print(f"Could not play sound: {e}")
        
        threading.Thread(target=_play, daemon=True).start()
    
    def handle_drowsy_alert(self, frame, state_info):
        """Handle drowsiness alert - visual, audio, and serial"""
        current_time = time.time()
        
        # Play sound alert
        if current_time - self.last_alert_time > self.config.SOUND_ALERT_INTERVAL:
            self.play_alert_sound()
            self.last_alert_time = current_time
        
        # Send DROWSY command to ESP32
        if current_time - self.last_serial_send_time > self.config.SERIAL_SEND_INTERVAL:
            if self.serial_comm.send_command("DROWSY"):
                print(f"[{time.strftime('%H:%M:%S')}] Sent DROWSY alert to ESP32")
                self.last_serial_send_time = current_time
        
        # Visual alerts
        self._draw_drowsy_visuals(frame)
    
    def handle_awake_signal(self):
        """Send AWAKE signal to ESP32"""
        if self.serial_comm.send_command("AWAKE"):
            print(f"[{time.strftime('%H:%M:%S')}] Sent AWAKE signal to ESP32")
    
    def _draw_drowsy_visuals(self, frame):
        """Draw visual alert indicators on frame"""
        cv2.putText(
            frame,
            "DROWSY ALERT!",
            (20, 150),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.5,
            (0, 0, 255),
            3
        )
        
        cv2.putText(
            frame,
            "ESP32 ALERTED!",
            (frame.shape[1] - 250, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 0, 255),
            2
        )
        
        # Flashing red border
        if int(time.time() * 2) % 2 == 0:
            cv2.rectangle(frame, (0, 0), (frame.shape[1]-1, frame.shape[0]-1), (0, 0, 255), 10)
    
    def draw_status_overlay(self, frame, state_info, eyes_count, avg_prob, serial_connected):
        """Draw status information overlay on frame"""
        # Main status
        status_color = (0, 255, 0) if state_info['status'] == "OPEN" else (0, 100, 255)
        cv2.putText(
            frame,
            f"Status: {state_info['status']} | Prob: {state_info['smoothed_prob']:.3f}",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            status_color,
            2
        )
        
        # Eye detection info
        cv2.putText(
            frame,
            f"Eyes: {eyes_count} | Raw: {avg_prob:.3f}",
            (20, 80),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            1
        )
        
        # Debug info
        debug_text = f"Threshold: {self.config.THRESHOLD_OPEN_TO_CLOSED:.2f} | "
        debug_text += f"History: {state_info['history_size']}"
        cv2.putText(
            frame,
            debug_text,
            (20, 100),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (200, 200, 200),
            1
        )
        
        # Frame counters
        cv2.putText(
            frame,
            f"Frames - Open:{state_info['open_counter']} Closed:{state_info['closed_counter']}",
            (20, 125),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            1
        )
        
        # Serial status
        serial_status = "ESP32: ON" if serial_connected else "ESP32: OFF"
        cv2.putText(
            frame,
            serial_status,
            (frame.shape[1] - 150, frame.shape[0] - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 255, 0) if serial_connected else (100, 100, 100),
            1
        )
    
    def draw_no_detection_message(self, frame, no_detection_counter):
        """Draw message when no eyes detected"""
        if no_detection_counter < 5:
            message = "Eyes lost - Repositioning..."
            color = (0, 200, 255)
        else:
            message = "No eyes detected - Adjust position and lighting"
            color = (0, 165, 255)
        
        cv2.putText(
            frame,
            message,
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            color,
            2
        )
        
        cv2.putText(
            frame,
            "Tips: Face camera directly, good lighting, remove glasses",
            (20, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (150, 150, 150),
            1
        )



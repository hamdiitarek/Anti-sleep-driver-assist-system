"""
Drowsiness detection module.
Handles model inference and state tracking.
"""

import os
import numpy as np
import tensorflow as tf

from drowsiness_detector.config import DetectionConfig


class DrowsinessDetector:
    """Handles model inference and drowsiness state tracking"""
    
    def __init__(self, config: DetectionConfig, model_path: str):
        self.config = config
        self.model_path = model_path
        
        # Load TensorFlow Lite model
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Model file not found: {model_path}")
        
        self.interpreter = tf.lite.Interpreter(model_path=model_path)
        self.interpreter.allocate_tensors()
        self.input_details = self.interpreter.get_input_details()
        self.output_details = self.interpreter.get_output_details()
        
        # State tracking
        self.closed_counter = 0
        self.open_counter = 0
        self.current_status = "OPEN"
        self.no_detection_counter = 0
        self.detection_history = []
    
    def get_model_info(self):
        """Get model information"""
        size_kb = os.path.getsize(self.model_path) / 1024
        return {
            'size_kb': size_kb,
            'input_shape': self.input_details[0]['shape'],
            'output_shape': self.output_details[0]['shape']
        }
    
    def predict_eye_state(self, eye_tensor):
        """Run model inference on eye tensor"""
        self.interpreter.set_tensor(self.input_details[0]["index"], eye_tensor)
        self.interpreter.invoke()
        output = self.interpreter.get_tensor(self.output_details[0]["index"])[0][0]
        
        # Dequantize output
        output_scale, output_zero_point = self.output_details[0]["quantization"]
        prob_closed = output_scale * (output - output_zero_point)
        
        # Clamp to [0, 1] range
        return max(0.0, min(1.0, prob_closed))
    
    def update_state(self, avg_prob_closed: float):
        """Update drowsiness state based on eye probabilities"""
        # Add to history
        self.detection_history.append(avg_prob_closed)
        if len(self.detection_history) > self.config.HISTORY_SIZE:
            self.detection_history.pop(0)
        
        # Calculate smoothed probability
        smoothed_prob = np.mean(self.detection_history) if self.detection_history else 0.0
        
        # Update state
        if smoothed_prob > self.config.THRESHOLD_OPEN_TO_CLOSED:
            self.closed_counter += 1
            self.open_counter = 0
            if self.closed_counter >= self.config.STATE_CHANGE_THRESHOLD:
                self.current_status = "CLOSED"
        else:
            self.open_counter += 1
            self.closed_counter = 0
            if self.open_counter >= self.config.STATE_CHANGE_THRESHOLD:
                self.current_status = "OPEN"
        
        self.no_detection_counter = 0
        return smoothed_prob
    
    def is_drowsy(self) -> bool:
        """Check if driver is drowsy"""
        return (self.current_status == "CLOSED" and
                self.closed_counter > self.config.DROWSY_THRESHOLD)
    
    def should_send_awake_signal(self) -> bool:
        """Check if should send AWAKE signal"""
        return (self.current_status == "OPEN" and
                self.open_counter == self.config.STATE_CHANGE_THRESHOLD)
    
    def reset_on_no_detection(self):
        """Reset state when no detection for extended period"""
        self.no_detection_counter += 1
        if self.no_detection_counter > self.config.NO_DETECTION_RESET_THRESHOLD:
            self.detection_history.clear()
            self.closed_counter = 0
            self.open_counter = 0
    
    def get_state_info(self):
        """Get current state information"""
        smoothed_prob = np.mean(self.detection_history) if self.detection_history else 0.0
        return {
            'status': self.current_status,
            'smoothed_prob': smoothed_prob,
            'open_counter': self.open_counter,
            'closed_counter': self.closed_counter,
            'history_size': len(self.detection_history)
        }



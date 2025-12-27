"""
Main entry point for ESP32 Drowsiness Detection System.
Orchestrates all components for real-time drowsiness detection.
"""

import os
import sys
import cv2
import numpy as np

# Add parent directory to path to import package
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from drowsiness_detector import (
    DetectionConfig,
    SerialCommunicator,
    FrameProcessor,
    DrowsinessDetector,
    AlertManager
)


def main():
    """Main execution function"""
    # Initialize configuration
    config = DetectionConfig()
    
    # Print startup banner
    print("=" * 60)
    print("ESP32 Drowsiness Detection System")
    print("=" * 60)
    
    # Check if model exists (look in models directory)
    model_path = os.path.join(os.path.dirname(__file__), '..', 'models', 'eye_model_int8.tflite')
    if not os.path.exists(model_path):
        print("\nError: eye_model_int8.tflite not found!")
        print("Please train the model first using the notebook.")
        return
    
    # Initialize detector
    detector = DrowsinessDetector(config, model_path)
    model_info = detector.get_model_info()
    print(f"\nModel size: {model_info['size_kb']:.2f} KB")
    print("Loading TFLite model...")
    print("TFLite model loaded successfully")
    print(f"Input shape: {model_info['input_shape']}")
    print(f"Output shape: {model_info['output_shape']}")
    
    # Initialize serial communication
    serial_comm = SerialCommunicator(config)
    serial_port = serial_comm.setup_connection()
    
    # Initialize frame processor
    frame_processor = FrameProcessor(config)
    
    # Initialize alert manager
    alert_manager = AlertManager(config, serial_comm)
    
    # Print startup info
    print("\n" + "=" * 60)
    print("Starting drowsiness detection with ESP32 integration...")
    print("Serial status:", "CONNECTED" if serial_comm.is_connected() else "DISABLED")
    print("Press 'q' or ESC to quit")
    print("=" * 60 + "\n")
    
    # Initialize camera
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open camera!")
        return
    
    # Main detection loop
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        frame = cv2.flip(frame, 1)
        gray_frame = frame_processor.preprocess_frame(frame)
        
        # Detect faces
        faces = frame_processor.detect_faces(gray_frame)
        
        eye_detected = False
        eyes_status = []
        
        for (x, y, w, h) in faces:
            # Draw face rectangle
            cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 0, 0), 2)
            
            # Extract eye region
            face_roi_gray, eye_region_start = frame_processor.extract_eye_region(gray_frame, (x, y, w, h))
            cv2.rectangle(frame, (x, y+eye_region_start), (x+w, y+int(h*config.EYE_REGION_END_RATIO)), (255, 255, 0), 1)
            
            # Detect eyes
            eyes = frame_processor.detect_eyes(face_roi_gray, w, h)
            
            # Validate and filter eyes
            valid_eyes = []
            for eye_rect in eyes:
                if frame_processor.validate_eye(eye_rect, w, face_roi_gray.shape[0]):
                    valid_eyes.append(eye_rect)
            
            # Draw all detected eyes (for debugging)
            for (ex, ey, ew, eh) in eyes:
                eye_x = x + ex
                eye_y = y + eye_region_start + ey
                cv2.rectangle(frame, (eye_x, eye_y), (eye_x + ew, eye_y + eh), (255, 255, 0), 1)
            
            # Select best eye pair
            valid_eyes = frame_processor.select_best_eye_pair(valid_eyes)
            
            # Process each valid eye
            for idx, (ex, ey, ew, eh) in enumerate(valid_eyes[:2]):
                eye_detected = True
                
                eye_x = x + ex
                eye_y = y + eye_region_start + ey
                cv2.rectangle(frame, (eye_x, eye_y), (eye_x + ew, eye_y + eh), (0, 255, 0), 3)
                
                # Extract and preprocess eye ROI
                padding = config.EYE_PADDING
                ey_start = max(0, ey - padding)
                ey_end = min(face_roi_gray.shape[0], ey + eh + padding)
                ex_start = max(0, ex - padding)
                ex_end = min(face_roi_gray.shape[1], ex + ew + padding)
                
                eye_roi = face_roi_gray[ey_start:ey_end, ex_start:ex_end]
                eye_tensor = frame_processor.preprocess_eye_roi(eye_roi, detector.input_details)
                
                if eye_tensor is not None:
                    # Run inference
                    prob_closed = detector.predict_eye_state(eye_tensor)
                    eyes_status.append(prob_closed)
                    
                    # Draw probability
                    eye_label = "L" if idx == 0 else "R"
                    prob_color = (0, 255, 0) if prob_closed < 0.5 else (0, 0, 255)
                    cv2.putText(
                        frame,
                        f"{eye_label}:{prob_closed:.2f}",
                        (eye_x, eye_y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.5,
                        prob_color,
                        2
                    )
            
            break  # Process only first face
        
        # Update state and handle alerts
        if eye_detected and len(eyes_status) > 0:
            avg_prob_closed = np.mean(eyes_status)
            smoothed_prob = detector.update_state(avg_prob_closed)
            state_info = detector.get_state_info()
            
            # Draw status overlay
            alert_manager.draw_status_overlay(
                frame, state_info, len(eyes_status), avg_prob_closed,
                serial_comm.is_connected()
            )
            
            # Handle drowsiness alert
            if detector.is_drowsy():
                alert_manager.handle_drowsy_alert(frame, state_info)
            elif detector.should_send_awake_signal():
                alert_manager.handle_awake_signal()
        else:
            detector.reset_on_no_detection()
            alert_manager.draw_no_detection_message(frame, detector.no_detection_counter)
        
        # Draw footer
        cv2.putText(
            frame,
            "Press 'q' or ESC to quit | Watch probability values",
            (20, frame.shape[0] - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (200, 200, 200),
            1
        )
        
        # Display frame
        cv2.imshow("TFLite Eye Drowsiness Test", frame)
        
        # Check for quit
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q") or key == 27:
            break
    
    # Cleanup
    cap.release()
    cv2.destroyAllWindows()
    
    # Close serial connection
    serial_comm.close()
    
    # Extra cleanup for OpenCV
    for _ in range(4):
        cv2.waitKey(1)
    
    print("\nDrowsiness detection stopped.")


if __name__ == "__main__":
    main()



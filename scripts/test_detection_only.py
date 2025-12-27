#!/usr/bin/env python3
"""
Test script for drowsiness detection without ESP32 hardware.
Tests the detection system independently - camera, face/eye detection, and ML model.
"""

import os
import sys
import cv2
import numpy as np

# Add parent directory to path to import package
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from drowsiness_detector import (
    DetectionConfig,
    FrameProcessor,
    DrowsinessDetector,
)


def main():
    """Test detection system without ESP32"""
    # Initialize configuration
    config = DetectionConfig()
    
    # Print startup banner
    print("=" * 60)
    print("Drowsiness Detection Test (No ESP32)")
    print("=" * 60)
    
    # Check if model exists
    model_path = os.path.join(os.path.dirname(__file__), '..', 'models', 'eye_model_int8.tflite')
    if not os.path.exists(model_path):
        print("\nError: eye_model_int8.tflite not found!")
        print("Please train the model first using the notebook.")
        return
    
    # Initialize detector
    print("\nInitializing detection components...")
    detector = DrowsinessDetector(config, model_path)
    model_info = detector.get_model_info()
    print(f"Model size: {model_info['size_kb']:.2f} KB")
    print(f"Input shape: {model_info['input_shape']}")
    print(f"Output shape: {model_info['output_shape']}")
    
    # Initialize frame processor
    frame_processor = FrameProcessor(config)
    print("Frame processor initialized")
    
    # Initialize camera
    print("\nInitializing camera...")
    print("Note: On macOS, you may need to grant camera permissions to Terminal/Python")
    print("Go to: System Settings > Privacy & Security > Camera")
    
    # Try different camera indices
    cap = None
    for camera_idx in range(3):  # Try cameras 0, 1, 2
        print(f"Trying camera {camera_idx}...")
        cap = cv2.VideoCapture(camera_idx)
        if cap.isOpened():
            # Test if we can actually read a frame
            ret, test_frame = cap.read()
            if ret and test_frame is not None:
                print(f"✓ Camera {camera_idx} opened successfully!")
                break
            else:
                cap.release()
                cap = None
        else:
            if cap:
                cap.release()
            cap = None
    
    if cap is None or not cap.isOpened():
        print("\n" + "=" * 60)
        print("ERROR: Could not open camera!")
        print("=" * 60)
        print("\nTroubleshooting:")
        print("1. Grant camera permissions:")
        print("   - System Settings > Privacy & Security > Camera")
        print("   - Enable Terminal or Python")
        print("\n2. Check if another app is using the camera")
        print("\n3. Try closing and reopening Terminal")
        print("\n4. On macOS, you may need to restart Terminal after granting permissions")
        return
    
    print("\n" + "=" * 60)
    print("Detection Test Started")
    print("Press 'q' or ESC to quit")
    print("=" * 60 + "\n")
    
    frame_count = 0
    
    # Main detection loop
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        frame_count += 1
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
        
        # Update state and display info
        if eye_detected and len(eyes_status) > 0:
            avg_prob_closed = np.mean(eyes_status)
            smoothed_prob = detector.update_state(avg_prob_closed)
            state_info = detector.get_state_info()
            
            # Draw status overlay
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
            
            cv2.putText(
                frame,
                f"Eyes: {len(eyes_status)} | Raw: {avg_prob_closed:.3f}",
                (20, 80),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                1
            )
            
            cv2.putText(
                frame,
                f"Frames - Open:{state_info['open_counter']} Closed:{state_info['closed_counter']}",
                (20, 110),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                1
            )
            
            # Check if drowsy
            if detector.is_drowsy():
                cv2.putText(
                    frame,
                    "DROWSY DETECTED!",
                    (20, 150),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1.5,
                    (0, 0, 255),
                    3
                )
                # Flashing red border
                if frame_count % 4 < 2:
                    cv2.rectangle(frame, (0, 0), (frame.shape[1]-1, frame.shape[0]-1), (0, 0, 255), 10)
        else:
            detector.reset_on_no_detection()
            if detector.no_detection_counter < 5:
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
        
        # Draw footer
        cv2.putText(
            frame,
            "Press 'q' or ESC to quit | Detection Test Mode (No ESP32)",
            (20, frame.shape[0] - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (200, 200, 200),
            1
        )
        
        # Display frame
        cv2.imshow("Drowsiness Detection Test (No ESP32)", frame)
        
        # Check for quit
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q") or key == 27:
            break
    
    # Cleanup
    cap.release()
    cv2.destroyAllWindows()
    
    # Print statistics
    print("\n" + "=" * 60)
    print("Detection Test Statistics")
    print("=" * 60)
    print(f"Total frames processed: {frame_count}")
    final_state = detector.get_state_info()
    print(f"Final status: {final_state['status']}")
    print(f"Final probability: {final_state['smoothed_prob']:.3f}")
    print("=" * 60)
    print("\nTest completed.")


if __name__ == "__main__":
    main()


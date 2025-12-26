import os
import cv2
import numpy as np
import time
import platform
import subprocess
import threading
import tensorflow as tf
import serial
import serial.tools.list_ports

from tensorflow.keras import layers, models
from sklearn.model_selection import train_test_split

# Configuration
IMG_SIZE = 24
DROWSY_THRESHOLD = 15
STATE_CHANGE_THRESHOLD = 5
HISTORY_SIZE = 10
THRESHOLD_OPEN_TO_CLOSED = 0.3  # Lowered from 0.5 for better sensitivity
THRESHOLD_CLOSED_TO_OPEN = 0.3  # Lowered from 0.5 for better sensitivity
SERIAL_SEND_INTERVAL = 3.0  # Send serial command every 3 seconds during drowsiness

print("=" * 60)
print("ESP32 Drowsiness Detection System")
print("=" * 60)

# Check if model exists
if not os.path.exists("eye_model_int8.tflite"):
    print("\nError: eye_model_int8.tflite not found!")
    print("Please train the model first using the notebook.")
    exit(1)

size_kb = os.path.getsize("eye_model_int8.tflite") / 1024
print(f"\nModel size: {size_kb:.2f} KB")


# Load Haar Cascade classifiers for face and eye detection
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')

# Sound alert settings
def play_alert_sound():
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

# Load TensorFlow Lite model
print("\nLoading TFLite model...")
interpreter = tf.lite.Interpreter(model_path="eye_model_int8.tflite")
interpreter.allocate_tensors()

input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()

print("TFLite model loaded successfully")
print(f"Input shape: {input_details[0]['shape']}")
print(f"Output shape: {output_details[0]['shape']}")


# Serial Communication Setup for ESP32
import serial
import serial.tools.list_ports

def list_serial_ports():
    """List all available serial ports"""
    ports = serial.tools.list_ports.comports()
    return [(port.device, port.description) for port in ports]

def setup_serial_connection():
    """Setup serial connection to ESP32"""
    ports = list_serial_ports()
    
    if not ports:
        print("No serial ports found!")
        return None
    
    print("\nAvailable Serial Ports:")
    print("-" * 60)
    for i, (device, description) in enumerate(ports, 1):
        print(f"{i}. {device} - {description}")
    print("-" * 60)
    
    choice = input("\nSelect port number (or press Enter to skip serial): ").strip()
    
    if choice == "":
        print("Serial communication disabled - running without ESP32 connection")
        return None
    
    try:
        port_index = int(choice) - 1
        port = ports[port_index][0]
        
        ser = serial.Serial(
            port=port,
            baudrate=115200,  # ESP32 uses 115200 baud
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=1
        )
        
        print(f"\nConnected to {port} at 115200 baud")
        print("Serial communication enabled!")
        
        # Send START command to ESP32
        ser.write(b'START\r\n')
        ser.flush()
        time.sleep(0.5)
        
        return ser
        
    except Exception as e:
        print(f"Error connecting to serial port: {e}")
        print("Continuing without serial connection...")
        return None

# Setup serial connection
serial_port = setup_serial_connection()

# Helper function to send serial commands safely
def send_serial_command(ser, command):
    """Send command to ESP32 over serial"""
    if ser is not None and ser.is_open:
        try:
            ser.write((command + '\r\n').encode('utf-8'))
            ser.flush()
            return True
        except Exception as e:
            print(f"Serial send error: {e}")
            return False
    return False

def preprocess_frame(frame):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)
    resized = cv2.resize(gray, (IMG_SIZE, IMG_SIZE))

    # Scale to int8 using input quantization params
    # input_details[0]['quantization'] = (scale, zero_point)
    scale, zero_point = input_details[0]['quantization']
    input_tensor = (resized / 255.0 / scale + zero_point).astype(np.int8)

    return input_tensor.reshape(1, IMG_SIZE, IMG_SIZE, 1)

# Main detection loop
print("\n" + "=" * 60)
print("Starting drowsiness detection with ESP32 integration...")
print("Serial status:", "CONNECTED" if serial_port else "DISABLED")
print("Press 'q' or ESC to quit")
print("=" * 60 + "\n")

cap = cv2.VideoCapture(0)

# Check if camera opened successfully
if not cap.isOpened():
    print("Error: Could not open camera!")
    exit(1)

closed_counter = 0
open_counter = 0
current_status = "OPEN"
STATE_CHANGE_THRESHOLD = 5
no_detection_counter = 0
detection_history = []
HISTORY_SIZE = 10
last_alert_time = 0
last_serial_send_time = 0

THRESHOLD_OPEN_TO_CLOSED = 0.5
THRESHOLD_CLOSED_TO_OPEN = 0.5
SERIAL_SEND_INTERVAL = 1.0  # Send serial command every 1 second during drowsiness

import time

# Helper function to send serial commands safely
def send_serial_command(ser, command):
    """Send command to ESP32 over serial"""
    if ser is not None and ser.is_open:
        try:
            ser.write((command + '\r\n').encode('utf-8'))
            ser.flush()
            return True
        except Exception as e:
            print(f"Serial send error: {e}")
            return False
    return False

print("Starting drowsiness detection with ESP32 integration...")
print("Serial status:", "CONNECTED" if serial_port else "DISABLED")
print("Press 'q' or ESC to quit\n")

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Apply CLAHE for better contrast in varying lighting
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
    gray_frame = clahe.apply(gray_frame)
    gray_frame = cv2.GaussianBlur(gray_frame, (3, 3), 0)

    # Improved face detection parameters
    faces = face_cascade.detectMultiScale(
        gray_frame, 
        scaleFactor=1.05,  # Smaller steps for better detection
        minNeighbors=4,    # Reduced for better sensitivity
        minSize=(80, 80),  # Slightly smaller minimum
        flags=cv2.CASCADE_SCALE_IMAGE
    )

    eye_detected = False
    eyes_status = []
    
    for (x, y, w, h) in faces:
        cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 0, 0), 2)
        
        # Improved eye region - focus on upper half of face
        eye_region_start = int(h * 0.15)  # Start slightly higher
        eye_region_end = int(h * 0.55)    # End slightly lower
        face_roi_gray = gray_frame[y+eye_region_start:y+eye_region_end, x:x+w]
        face_roi_color = frame[y+eye_region_start:y+eye_region_end, x:x+w]
        
        # Apply additional preprocessing to eye region
        face_roi_gray = cv2.equalizeHist(face_roi_gray)
        
        cv2.rectangle(frame, (x, y+eye_region_start), (x+w, y+eye_region_end), (255, 255, 0), 1)
        
        # Improved eye detection parameters
        eyes = eye_cascade.detectMultiScale(
            face_roi_gray, 
            scaleFactor=1.03,    # Smaller steps for more accuracy
            minNeighbors=4,      # Reduced for better sensitivity
            minSize=(20, 15),    # Smaller minimum for better detection
            maxSize=(int(w*0.4), int(h*0.3))  # Larger maximum range
        )
        
        valid_eyes = []
        for (ex, ey, ew, eh) in eyes:
            aspect_ratio = ew / eh if eh > 0 else 0
            horizontal_pos = (ex + ew/2) / w
            vertical_pos = ey / face_roi_gray.shape[0] if face_roi_gray.shape[0] > 0 else 0
            
            # Improved validation criteria
            if (0.7 <= aspect_ratio <= 3.0 and      # Wider range for aspect ratio
                0.1 <= horizontal_pos <= 0.9 and    # More lenient horizontal position
                0.05 <= vertical_pos <= 0.95 and    # More lenient vertical position
                ew > 20 and eh > 12):               # Smaller minimum size
                valid_eyes.append((ex, ey, ew, eh))
        
        # Sort by horizontal position (left to right)
        valid_eyes = sorted(valid_eyes, key=lambda e: e[0])
        
        # If more than 2 eyes detected, pick the best pair based on symmetry
        if len(valid_eyes) > 2:
            max_separation = 0
            best_pair = valid_eyes[:2]
            for i in range(len(valid_eyes)-1):
                for j in range(i+1, len(valid_eyes)):
                    separation = abs(valid_eyes[j][0] - valid_eyes[i][0])
                    # Check vertical alignment too
                    vertical_diff = abs(valid_eyes[i][1] - valid_eyes[j][1])
                    if separation > max_separation and vertical_diff < 20:  # Eyes should be roughly aligned
                        max_separation = separation
                        best_pair = [valid_eyes[i], valid_eyes[j]]
            valid_eyes = sorted(best_pair, key=lambda e: e[0])
        
        # Draw all detected eyes (before filtering) in cyan for debugging
        for (ex, ey, ew, eh) in eyes:
            eye_x = x + ex
            eye_y = y + eye_region_start + ey
            cv2.rectangle(frame, (eye_x, eye_y), (eye_x + ew, eye_y + eh), (255, 255, 0), 1)
        
        for idx, (ex, ey, ew, eh) in enumerate(valid_eyes[:2]):
            eye_detected = True
            
            eye_x = x + ex
            eye_y = y + eye_region_start + ey
            # Draw valid eyes in bright green
            cv2.rectangle(frame, (eye_x, eye_y), (eye_x + ew, eye_y + eh), (0, 255, 0), 3)
            
            # Larger padding for better context
            padding = 8
            ey_start = max(0, ey - padding)
            ey_end = min(face_roi_gray.shape[0], ey + eh + padding)
            ex_start = max(0, ex - padding)
            ex_end = min(face_roi_gray.shape[1], ex + ew + padding)
            
            eye_roi = face_roi_gray[ey_start:ey_end, ex_start:ex_end]
            
            if eye_roi.size != 0 and eye_roi.shape[0] > 8 and eye_roi.shape[1] > 8:
                # Enhanced preprocessing for eye ROI
                eye_resized = cv2.equalizeHist(eye_roi)
                
                # Apply bilateral filter to reduce noise while preserving edges
                eye_resized = cv2.bilateralFilter(eye_resized, 5, 50, 50)
                
                eye_resized = cv2.resize(eye_resized, (IMG_SIZE, IMG_SIZE))
                
                scale, zero_point = input_details[0]['quantization']
                input_tensor = (eye_resized / 255.0 / scale + zero_point).astype(np.int8)
                input_tensor = input_tensor.reshape(1, IMG_SIZE, IMG_SIZE, 1)
                
                interpreter.set_tensor(input_details[0]["index"], input_tensor)
                interpreter.invoke()
                
                output = interpreter.get_tensor(output_details[0]["index"])[0][0]
                
                output_scale, output_zero_point = output_details[0]["quantization"]
                prob_closed = output_scale * (output - output_zero_point)
                
                # Clamp to [0, 1] range
                prob_closed = max(0.0, min(1.0, prob_closed))
                
                # The model outputs: 0 = Open, 1 = Closed
                # But if it's inverted, uncomment the line below:
                # prob_closed = 1.0 - prob_closed
                
                eyes_status.append(prob_closed)
                
                eye_label = "L" if idx == 0 else "R"
                # Show probability with color coding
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
        
        break
    
    if eye_detected and len(eyes_status) > 0:
        avg_prob_closed = np.mean(eyes_status)
        
        detection_history.append(avg_prob_closed)
        if len(detection_history) > HISTORY_SIZE:
            detection_history.pop(0)
        
        smoothed_prob = np.mean(detection_history)
        
        if smoothed_prob > THRESHOLD_OPEN_TO_CLOSED:
            closed_counter += 1
            open_counter = 0
            if closed_counter >= STATE_CHANGE_THRESHOLD:
                current_status = "CLOSED"
        else:
            open_counter += 1
            closed_counter = 0
            if open_counter >= STATE_CHANGE_THRESHOLD:
                current_status = "OPEN"
        
        no_detection_counter = 0
        
        status_color = (0, 255, 0) if current_status == "OPEN" else (0, 100, 255)
        cv2.putText(
            frame,
            f"Status: {current_status} | Prob: {smoothed_prob:.3f}",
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
        
        # Add debug info to help diagnose
        debug_text = f"Threshold: {THRESHOLD_OPEN_TO_CLOSED:.2f} | "
        debug_text += f"History: {len(detection_history)}"
        cv2.putText(
            frame,
            debug_text,
            (20, 100),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (200, 200, 200),
            1
        )
        
        cv2.putText(
            frame,
            f"Frames - Open:{open_counter} Closed:{closed_counter}",
            (20, 125),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            1
        )
        
        # Serial status indicator
        serial_status = "ESP32: ON" if serial_port else "ESP32: OFF"
        cv2.putText(
            frame,
            serial_status,
            (frame.shape[1] - 150, frame.shape[0] - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 255, 0) if serial_port else (100, 100, 100),
            1
        )
        
        # Check drowsiness and send serial command
        if current_status == "CLOSED" and closed_counter > DROWSY_THRESHOLD:
            current_time = time.time()
            
            # Play sound alert
            if current_time - last_alert_time > 3.0:
                play_alert_sound()
                last_alert_time = current_time
            
            # Send DROWSY command to ESP32 for LED/Buzzer activation
            if current_time - last_serial_send_time > SERIAL_SEND_INTERVAL:
                if send_serial_command(serial_port, "DROWSY"):
                    print(f"[{time.strftime('%H:%M:%S')}] Sent DROWSY alert to ESP32")
                    last_serial_send_time = current_time
            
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
            
            if closed_counter % 4 < 2:
                cv2.rectangle(frame, (0, 0), (frame.shape[1]-1, frame.shape[0]-1), (0, 0, 255), 10)
        else:
            # Send AWAKE signal when driver becomes alert again
            if current_status == "OPEN" and open_counter == STATE_CHANGE_THRESHOLD:
                if send_serial_command(serial_port, "AWAKE"):
                    print(f"[{time.strftime('%H:%M:%S')}] Sent AWAKE signal to ESP32")
    else:
        no_detection_counter += 1
        
        if no_detection_counter > 15:
            detection_history.clear()
            closed_counter = 0
            open_counter = 0
        
        # Helpful feedback messages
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
        
        # Show tips
        cv2.putText(
            frame,
            "Tips: Face camera directly, good lighting, remove glasses",
            (20, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (150, 150, 150),
            1
        )

    cv2.putText(
        frame,
        "Press 'q' or ESC to quit | Watch probability values",
        (20, frame.shape[0] - 20),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (200, 200, 200),
        1
    )

    cv2.imshow("TFLite Eye Drowsiness Test", frame)

    key = cv2.waitKey(1) & 0xFF
    if key == ord("q") or key == 27:
        break

# Cleanup
cap.release()
cv2.destroyAllWindows()

# Close serial connection
if serial_port and serial_port.is_open:
    send_serial_command(serial_port, "AWAKE")  # Clear any alerts
    serial_port.close()
    print("Serial connection closed")

cv2.waitKey(1)
cv2.waitKey(1)
cv2.waitKey(1)
cv2.waitKey(1)

print("\nDrowsiness detection stopped.")

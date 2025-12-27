"""
Frame processing module for face and eye detection.
Handles frame preprocessing, face detection, and eye extraction.
"""

import cv2
import numpy as np

from drowsiness_detector.config import DetectionConfig


class FrameProcessor:
    """Handles frame preprocessing, face detection, and eye extraction"""
    
    def __init__(self, config: DetectionConfig):
        self.config = config
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        self.eye_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_eye.xml'
        )
        self.clahe = cv2.createCLAHE(
            clipLimit=config.CLAHE_CLIP_LIMIT,
            tileGridSize=config.CLAHE_TILE_GRID_SIZE
        )
    
    def preprocess_frame(self, frame):
        """Preprocess frame for face detection"""
        gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray_frame = self.clahe.apply(gray_frame)
        gray_frame = cv2.GaussianBlur(
            gray_frame,
            self.config.GAUSSIAN_BLUR_KERNEL,
            0
        )
        return gray_frame
    
    def detect_faces(self, gray_frame):
        """Detect faces in the frame"""
        return self.face_cascade.detectMultiScale(
            gray_frame,
            scaleFactor=self.config.FACE_SCALE_FACTOR,
            minNeighbors=self.config.FACE_MIN_NEIGHBORS,
            minSize=self.config.FACE_MIN_SIZE,
            flags=cv2.CASCADE_SCALE_IMAGE
        )
    
    def extract_eye_region(self, gray_frame, face_rect):
        """Extract eye region from face"""
        x, y, w, h = face_rect
        eye_region_start = int(h * self.config.EYE_REGION_START_RATIO)
        eye_region_end = int(h * self.config.EYE_REGION_END_RATIO)
        face_roi_gray = gray_frame[y+eye_region_start:y+eye_region_end, x:x+w]
        face_roi_gray = cv2.equalizeHist(face_roi_gray)
        return face_roi_gray, eye_region_start
    
    def detect_eyes(self, face_roi_gray, face_width, face_height):
        """Detect eyes in the face ROI"""
        eyes = self.eye_cascade.detectMultiScale(
            face_roi_gray,
            scaleFactor=self.config.EYE_SCALE_FACTOR,
            minNeighbors=self.config.EYE_MIN_NEIGHBORS,
            minSize=self.config.EYE_MIN_SIZE,
            maxSize=(int(face_width*0.4), int(face_height*0.3))
        )
        return eyes
    
    def validate_eye(self, eye_rect, face_width, face_roi_height):
        """Validate if detected eye meets criteria"""
        ex, ey, ew, eh = eye_rect
        aspect_ratio = ew / eh if eh > 0 else 0
        horizontal_pos = (ex + ew/2) / face_width
        vertical_pos = ey / face_roi_height if face_roi_height > 0 else 0
        
        return (self.config.EYE_ASPECT_RATIO_MIN <= aspect_ratio <= self.config.EYE_ASPECT_RATIO_MAX and
                self.config.EYE_HORIZONTAL_POS_MIN <= horizontal_pos <= self.config.EYE_HORIZONTAL_POS_MAX and
                self.config.EYE_VERTICAL_POS_MIN <= vertical_pos <= self.config.EYE_VERTICAL_POS_MAX and
                ew > self.config.EYE_MIN_WIDTH and
                eh > self.config.EYE_MIN_HEIGHT)
    
    def select_best_eye_pair(self, valid_eyes):
        """Select the best pair of eyes from multiple detections"""
        if len(valid_eyes) <= 2:
            return sorted(valid_eyes, key=lambda e: e[0])
        
        # Find pair with maximum horizontal separation and vertical alignment
        max_separation = 0
        best_pair = valid_eyes[:2]
        for i in range(len(valid_eyes)-1):
            for j in range(i+1, len(valid_eyes)):
                separation = abs(valid_eyes[j][0] - valid_eyes[i][0])
                vertical_diff = abs(valid_eyes[i][1] - valid_eyes[j][1])
                if (separation > max_separation and
                    vertical_diff < self.config.EYE_VERTICAL_ALIGNMENT_THRESHOLD):
                    max_separation = separation
                    best_pair = [valid_eyes[i], valid_eyes[j]]
        return sorted(best_pair, key=lambda e: e[0])
    
    def preprocess_eye_roi(self, eye_roi, input_details):
        """Preprocess eye ROI for model inference"""
        if eye_roi.size == 0 or eye_roi.shape[0] <= 8 or eye_roi.shape[1] <= 8:
            return None
        
        # Enhanced preprocessing
        eye_resized = cv2.equalizeHist(eye_roi)
        eye_resized = cv2.bilateralFilter(
            eye_resized,
            self.config.BILATERAL_FILTER_D,
            self.config.BILATERAL_FILTER_SIGMA_COLOR,
            self.config.BILATERAL_FILTER_SIGMA_SPACE
        )
        eye_resized = cv2.resize(eye_resized, (self.config.IMG_SIZE, self.config.IMG_SIZE))
        
        # Quantize for int8 model
        scale, zero_point = input_details[0]['quantization']
        input_tensor = (eye_resized / 255.0 / scale + zero_point).astype(np.int8)
        return input_tensor.reshape(1, self.config.IMG_SIZE, self.config.IMG_SIZE, 1)



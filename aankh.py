"""
AANKH - Adjustment Algorithm for Nurturing Keen Sights and Health
A laptop-based health monitoring system that tracks posture, eye strain, and ambient brightness.
"""

import cv2
import numpy as np
import json
import time
import os
from datetime import datetime
from typing import Optional, Tuple, Dict
import tkinter as tk
from tkinter import ttk
import threading
from PIL import Image, ImageTk, ImageEnhance, ImageFilter
import random
from collections import deque
import ctypes

# Try to import MediaPipe (not available in Python 3.13+)
try:
    import mediapipe as mp
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False
    print("WARNING: MediaPipe not available")
    print("         Using fallback OpenCV face detection instead")
    print("         For full features, use Python 3.8-3.12")
    mp = None

try:
    import screen_brightness_control as sbc
except Exception as e:
    print(f"Warning: screen-brightness-control not available: {e}")
    sbc = None

try:
    from plyer import notification
except Exception as e:
    print(f"Warning: plyer not available: {e}")
    notification = None


class HealthMonitor:
    """Core monitoring engine for AANKH system."""
    
    def __init__(self, config_path: str = "config.json"):
        """Initialize the health monitor with configuration."""
        self.config = self._load_config(config_path)
        
        # Initialize face detection (MediaPipe or OpenCV fallback)
        self.use_mediapipe = MEDIAPIPE_AVAILABLE
        
        if MEDIAPIPE_AVAILABLE:
            self.mp_face_mesh = mp.solutions.face_mesh
            self.face_mesh = self.mp_face_mesh.FaceMesh(
                max_num_faces=1,
                refine_landmarks=True,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
            self.face_detector = None
        else:
            # Fallback to OpenCV Haar Cascade
            self.mp_face_mesh = None
            self.face_mesh = None
            # Load OpenCV's face detector
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            self.face_detector = cv2.CascadeClassifier(cascade_path)
            # Load eye cascade for eye tracking
            eye_cascade_path = cv2.data.haarcascades + 'haarcascade_eye.xml'
            self.eye_detector = cv2.CascadeClassifier(eye_cascade_path)
            print("   Using OpenCV Haar Cascade for face and eye detection")
        
        # Initialize camera with DirectShow on Windows for better compatibility
        import platform
        if platform.system() == 'Windows':
            self.cap = cv2.VideoCapture(self.config['camera']['device_id'], cv2.CAP_DSHOW)
        else:
            self.cap = cv2.VideoCapture(self.config['camera']['device_id'])
        
        # Verify camera is accessible
        if not self.cap.isOpened():
            print("\n" + "="*70)
            print("ERROR: Cannot access camera!")
            print("="*70)
            print("Possible reasons:")
            print("  1. Another application is using the camera")
            print("     (Teams, Zoom, Skype, Discord, OBS, etc.)")
            print("  2. Camera permissions denied in Windows Settings")
            print("  3. Camera disabled or disconnected")
            print("\nPlease close other apps using the camera and try again.")
            print("="*70 + "\n")
            raise RuntimeError("Camera not accessible")
        
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.config['camera']['resolution'][0])
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config['camera']['resolution'][1])
        
        # Test frame capture
        ret, test_frame = self.cap.read()
        if not ret:
            print("\n" + "="*70)
            print("ERROR: Camera opened but cannot capture frames!")
            print("="*70)
            print("This might be a driver or hardware issue.")
            print("Try:")
            print("  1. Restarting your computer")
            print("  2. Updating camera drivers")
            print("  3. Checking Device Manager for camera status")
            print("="*70 + "\n")
            self.cap.release()
            raise RuntimeError("Cannot capture frames from camera")
        
        print(f"   Camera initialized successfully: {test_frame.shape[1]}x{test_frame.shape[0]}")
        
        # Tracking variables
        self.blink_counter = 0
        self.blink_times = []
        self.last_alert_time = 0
        self.last_break_reminder = time.time()
        self.ear_history = []
        self.last_blink_time = 0
        self.blink_threshold = 3  # frames for blink detection in fallback mode
        
        # Session metrics
        self.session_start = datetime.now()
        self.metrics_history = []
        
        # Create logs directory
        if self.config['logging']['enabled']:
            os.makedirs(self.config['logging']['log_directory'], exist_ok=True)
    
    def _load_config(self, config_path: str) -> Dict:
        """Load configuration from JSON file."""
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Config file {config_path} not found. Using defaults.")
            return self._default_config()
    
    def _default_config(self) -> Dict:
        """Return default configuration."""
        return {
            "camera": {"device_id": 0, "fps": 30, "resolution": [640, 480]},
            "thresholds": {
                "min_safe_distance_cm": 30,
                "max_safe_distance_cm": 100,
                "min_blinks_per_minute": 5,
                "low_ambient_threshold": 50,
                "eye_aspect_ratio_threshold": 0.25
            },
            "brightness": {
                "auto_adjust": True,
                "min_brightness": 20,
                "max_brightness": 100,
                "adjustment_step": 5
            },
            "alerts": {
                "enabled": True,
                "alert_interval_seconds": 300,
                "sound_enabled": False,
                "break_reminder_minutes": 20
            },
            "logging": {
                "enabled": True,
                "log_directory": "logs",
                "csv_export": True,
                "log_interval_seconds": 5
            },
            "display": {
                "show_gui": True,
                "show_webcam_feed": True,
                "update_interval_ms": 100
            }
        }
    
    def calculate_eye_aspect_ratio(self, landmarks, eye_indices) -> float:
        """
        Calculate Eye Aspect Ratio (EAR) for blink detection.
        EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)
        """
        points = [landmarks[i] for i in eye_indices]
        
        # Vertical eye distances
        v1 = np.linalg.norm(np.array(points[1]) - np.array(points[5]))
        v2 = np.linalg.norm(np.array(points[2]) - np.array(points[4]))
        
        # Horizontal eye distance
        h = np.linalg.norm(np.array(points[0]) - np.array(points[3]))
        
        # Calculate EAR
        ear = (v1 + v2) / (2.0 * h) if h > 0 else 0
        return ear
    
    def estimate_distance(self, landmarks, frame_width: int) -> float:
        """
        Estimate head-to-screen distance based on face width in pixels.
        Uses approximate facial width of 14-16 cm and camera focal length.
        """
        # Use face width landmarks (left to right temple)
        left_point = landmarks[234]  # Left temple
        right_point = landmarks[454]  # Right temple
        
        face_width_pixels = abs(right_point[0] - left_point[0]) * frame_width
        
        # Approximate calculation (calibration may be needed)
        # Assuming average face width of 15 cm and focal length estimation
        FOCAL_LENGTH = 600  # Approximate for standard webcam
        FACE_WIDTH_CM = 15
        
        if face_width_pixels > 0:
            distance_cm = (FACE_WIDTH_CM * FOCAL_LENGTH) / face_width_pixels
            return distance_cm
        return 0
    
    def calculate_ambient_brightness(self, frame) -> float:
        """Calculate ambient brightness from webcam frame."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return np.mean(gray)
    
    def get_blink_rate(self) -> float:
        """Calculate blinks per minute."""
        current_time = time.time()
        # Keep only blinks from last minute
        self.blink_times = [t for t in self.blink_times if current_time - t < 60]
        return len(self.blink_times)
    
    def adjust_brightness(self, ambient: float, distance: float):
        """Automatically adjust screen brightness based on conditions."""
        if not self.config['brightness']['auto_adjust'] or sbc is None:
            return
        
        try:
            current_brightness = sbc.get_brightness()[0]
            
            # Determine target brightness
            target_brightness = current_brightness
            
            # Dim screen in low ambient light
            if ambient < self.config['thresholds']['low_ambient_threshold']:
                target_brightness = max(
                    self.config['brightness']['min_brightness'],
                    current_brightness - self.config['brightness']['adjustment_step']
                )
            
            # Adjust based on distance (too close = lower brightness)
            if distance < self.config['thresholds']['min_safe_distance_cm']:
                target_brightness = max(
                    self.config['brightness']['min_brightness'],
                    target_brightness - self.config['brightness']['adjustment_step']
                )
            
            # Apply adjustment
            if abs(target_brightness - current_brightness) >= self.config['brightness']['adjustment_step']:
                sbc.set_brightness(int(target_brightness))
        
        except Exception as e:
            print(f"Brightness adjustment error: {e}")
    
    def send_alert(self, message: str):
        """Send system notification alert."""
        if not self.config['alerts']['enabled'] or notification is None:
            return
        
        current_time = time.time()
        if current_time - self.last_alert_time < self.config['alerts']['alert_interval_seconds']:
            return
        
        try:
            notification.notify(
                title="AANKH Health Alert",
                message=message,
                app_name="AANKH",
                timeout=10
            )
            self.last_alert_time = current_time
        except Exception as e:
            print(f"Notification error: {e}")
    
    def calculate_health_score(self, distance: float, blink_rate: float, ambient: float) -> float:
        """
        Calculate overall health score (0-100).
        Higher is better.
        """
        score = 100
        
        # Distance penalty
        if distance < self.config['thresholds']['min_safe_distance_cm']:
            score -= 30
        elif distance > self.config['thresholds']['max_safe_distance_cm']:
            score -= 15
        
        # Blink rate penalty
        if blink_rate < self.config['thresholds']['min_blinks_per_minute']:
            score -= 25
        
        # Ambient brightness penalty
        if ambient < self.config['thresholds']['low_ambient_threshold']:
            score -= 20
        
        return max(0, score)
    
    def log_metrics(self, metrics: Dict):
        """Log session metrics to file."""
        if not self.config['logging']['enabled']:
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = os.path.join(
            self.config['logging']['log_directory'],
            f"session_{self.session_start.strftime('%Y%m%d_%H%M%S')}.csv"
        )
        
        # Create or append to CSV
        file_exists = os.path.exists(log_file)
        with open(log_file, 'a') as f:
            if not file_exists:
                f.write("timestamp,distance_cm,ambient_brightness,eyes_detected\n")
            
            f.write(f"{timestamp},{metrics['distance']:.2f},"
                   f"{metrics['ambient']:.2f},{metrics.get('eyes_detected', 0)}\n")
    
    def process_frame(self, frame) -> Tuple[Optional[Dict], np.ndarray]:
        """
        Process a single frame and extract health metrics.
        Returns: (metrics_dict, annotated_frame)
        """
        annotated_frame = frame.copy()
        
        if self.use_mediapipe:
            return self._process_frame_mediapipe(frame, annotated_frame)
        else:
            return self._process_frame_opencv(frame, annotated_frame)
    
    def _process_frame_mediapipe(self, frame, annotated_frame) -> Tuple[Optional[Dict], np.ndarray]:
        """Process frame using MediaPipe Face Mesh."""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb_frame)
        
        metrics = None
        
        if results.multi_face_landmarks:
            face_landmarks = results.multi_face_landmarks[0]
            
            # Extract normalized landmarks
            h, w, _ = frame.shape
            landmarks = [(lm.x, lm.y, lm.z) for lm in face_landmarks.landmark]
            
            # Calculate distance
            distance = self.estimate_distance(landmarks, w)
            
            # Calculate eye aspect ratios for both eyes
            LEFT_EYE = [33, 160, 158, 133, 153, 144]
            RIGHT_EYE = [362, 385, 387, 263, 373, 380]
            
            left_ear = self.calculate_eye_aspect_ratio(landmarks, LEFT_EYE)
            right_ear = self.calculate_eye_aspect_ratio(landmarks, RIGHT_EYE)
            avg_ear = (left_ear + right_ear) / 2
            
            # Blink detection
            self.ear_history.append(avg_ear)
            if len(self.ear_history) > 5:
                self.ear_history.pop(0)
            
            if avg_ear < self.config['thresholds']['eye_aspect_ratio_threshold']:
                if len(self.ear_history) >= 3 and all(
                    e >= self.config['thresholds']['eye_aspect_ratio_threshold'] 
                    for e in self.ear_history[:-1]
                ):
                    self.blink_counter += 1
                    self.blink_times.append(time.time())
            
            # Calculate ambient brightness
            ambient = self.calculate_ambient_brightness(frame)
            
            # Get blink rate
            blink_rate = self.get_blink_rate()
            
            # Calculate health score
            health_score = self.calculate_health_score(distance, blink_rate, ambient)
            
            # Prepare metrics
            metrics = {
                'distance': distance,
                'blink_rate': blink_rate,
                'ambient': ambient,
                'health_score': health_score,
                'ear': avg_ear
            }
            
            # Auto-adjust brightness
            self.adjust_brightness(ambient, distance)
            
            # Check for alerts
            if distance < self.config['thresholds']['min_safe_distance_cm']:
                self.send_alert("⚠️ You're too close to the screen! Move back.")
            
            if blink_rate < self.config['thresholds']['min_blinks_per_minute']:
                self.send_alert("👁️ Low blink rate detected. Remember to blink!")
            
            # Break reminder
            if time.time() - self.last_break_reminder > self.config['alerts']['break_reminder_minutes'] * 60:
                self.send_alert("☕ Time for a break! Rest your eyes.")
                self.last_break_reminder = time.time()
            
            # Draw landmarks on frame
            if self.config['display']['show_webcam_feed']:
                for landmark in face_landmarks.landmark:
                    x = int(landmark.x * w)
                    y = int(landmark.y * h)
                    cv2.circle(annotated_frame, (x, y), 1, (0, 255, 0), -1)
                
                # Draw distance and metrics
                cv2.putText(annotated_frame, f"Distance: {distance:.1f}cm", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                cv2.putText(annotated_frame, f"Blinks/min: {blink_rate:.0f}", 
                           (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                cv2.putText(annotated_frame, f"Health: {health_score:.0f}%", 
                           (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        return metrics, annotated_frame
    
    def _process_frame_opencv(self, frame, annotated_frame) -> Tuple[Optional[Dict], np.ndarray]:
        """Process frame using OpenCV Haar Cascade with improved eye tracking."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_detector.detectMultiScale(gray, 1.3, 5)
        
        metrics = None
        h, w, _ = frame.shape
        
        if len(faces) > 0:
            # Use largest face
            face = max(faces, key=lambda f: f[2] * f[3])
            x, y, fw, fh = face
            
            # Estimate distance based on face width
            FOCAL_LENGTH = 600
            FACE_WIDTH_CM = 15
            distance = (FACE_WIDTH_CM * FOCAL_LENGTH) / fw if fw > 0 else 0
            
            # Only detect eyes in UPPER HALF of face (to avoid detecting mouth/nose)
            eye_region_height = int(fh * 0.6)  # Top 60% of face
            roi_gray = gray[y:y+eye_region_height, x:x+fw]
            roi_color = annotated_frame[y:y+eye_region_height, x:x+fw]
            
            # Detect eyes with stricter parameters
            eyes_detected = self.eye_detector.detectMultiScale(roi_gray, 1.15, 7, minSize=(20, 20))
            
            # Filter eyes: keep 1 or 2 eyes that are in the upper face region
            valid_eyes = []
            if len(eyes_detected) >= 1:
                # Sort by area (width * height) and take top 2 largest
                sorted_eyes = sorted(eyes_detected, key=lambda e: e[2] * e[3], reverse=True)[:2]
                # Sort horizontally (left to right)
                sorted_eyes = sorted(sorted_eyes, key=lambda e: e[0])
                
                # If we have 2 eyes, check if they're roughly horizontally aligned
                if len(sorted_eyes) == 2:
                    ey1, ey2 = sorted_eyes[0][1], sorted_eyes[1][1]
                    if abs(ey1 - ey2) < sorted_eyes[0][3] * 0.5:
                        valid_eyes = sorted_eyes
                    else:
                        # If not aligned, just take the larger one
                        valid_eyes = [sorted_eyes[0]]
                elif len(sorted_eyes) == 1:
                    # Only one eye detected, that's fine
                    valid_eyes = sorted_eyes
            
            # Calculate ambient brightness
            ambient = self.calculate_ambient_brightness(frame)
            
            # Prepare metrics (removed blink_rate and health_score)
            metrics = {
                'distance': distance,
                'ambient': ambient,
                'eyes_detected': len(valid_eyes)
            }
            
            # Auto-adjust brightness
            self.adjust_brightness(ambient, distance)
            
            # Draw visualizations
            if self.config['display']['show_webcam_feed']:
                # Draw face bounding box (green)
                cv2.rectangle(annotated_frame, (x, y), (x+fw, y+fh), (0, 255, 0), 2)
                cv2.putText(annotated_frame, "FACE", (x, y-10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                
                # Draw eyes with bounding boxes (only valid eyes)
                for i, (ex, ey, ew, eh) in enumerate(valid_eyes):
                    # Eye bounding box (cyan)
                    eye_x, eye_y = x + ex, y + ey
                    cv2.rectangle(annotated_frame, (eye_x, eye_y), 
                                (eye_x+ew, eye_y+eh), (255, 255, 0), 2)
                    
                    # Label eye
                    eye_label = "LEFT EYE" if i == 0 else "RIGHT EYE"
                    cv2.putText(annotated_frame, eye_label, (eye_x, eye_y-5), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
                    # Estimate pupil/cornea center (center of eye box)
                    pupil_x = eye_x + ew // 2
                    pupil_y = eye_y + eh // 2
                    
                    # Draw pupil/cornea marker (red circle)
                    cv2.circle(annotated_frame, (pupil_x, pupil_y), 
                              int(ew * 0.2), (0, 0, 255), 2)
                    cv2.circle(annotated_frame, (pupil_x, pupil_y), 
                              3, (0, 0, 255), -1)
                    cv2.putText(annotated_frame, "PUPIL", (pupil_x+10, pupil_y), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 0, 255), 1)
                
                # Draw metrics overlay (simplified - only distance)
                cv2.putText(annotated_frame, f"Distance: {distance:.1f}cm", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                # Eye tracking status
                eye_status = f"Eyes: {len(valid_eyes)} detected"
                status_color = (0, 255, 0) if len(valid_eyes) == 2 else (0, 165, 255)
                cv2.putText(annotated_frame, eye_status, 
                           (10, h-40), cv2.FONT_HERSHEY_SIMPLEX, 0.6, status_color, 2)
        
        return metrics, annotated_frame
    
    def process_frame_OLD_REMOVE_THIS(self, frame) -> Tuple[Optional[Dict], np.ndarray]:
        """
        Process a single frame and extract health metrics.
        Returns: (metrics_dict, annotated_frame)
        """
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb_frame)
        
        metrics = None
        annotated_frame = frame.copy()
        
        if results.multi_face_landmarks:
            face_landmarks = results.multi_face_landmarks[0]
            
            # Extract normalized landmarks
            h, w, _ = frame.shape
            landmarks = [(lm.x, lm.y, lm.z) for lm in face_landmarks.landmark]
            
            # Calculate distance
            distance = self.estimate_distance(landmarks, w)
            
            # Calculate eye aspect ratios for both eyes
            LEFT_EYE = [33, 160, 158, 133, 153, 144]
            RIGHT_EYE = [362, 385, 387, 263, 373, 380]
            
            left_ear = self.calculate_eye_aspect_ratio(landmarks, LEFT_EYE)
            right_ear = self.calculate_eye_aspect_ratio(landmarks, RIGHT_EYE)
            avg_ear = (left_ear + right_ear) / 2
            
            # Blink detection
            self.ear_history.append(avg_ear)
            if len(self.ear_history) > 5:
                self.ear_history.pop(0)
            
            if avg_ear < self.config['thresholds']['eye_aspect_ratio_threshold']:
                if len(self.ear_history) >= 3 and all(
                    e >= self.config['thresholds']['eye_aspect_ratio_threshold'] 
                    for e in self.ear_history[:-1]
                ):
                    self.blink_counter += 1
                    self.blink_times.append(time.time())
            
            # Calculate ambient brightness
            ambient = self.calculate_ambient_brightness(frame)
            
            # Get blink rate
            blink_rate = self.get_blink_rate()
            
            # Calculate health score
            health_score = self.calculate_health_score(distance, blink_rate, ambient)
            
            # Prepare metrics
            metrics = {
                'distance': distance,
                'blink_rate': blink_rate,
                'ambient': ambient,
                'health_score': health_score,
                'ear': avg_ear
            }
            
            # Auto-adjust brightness
            self.adjust_brightness(ambient, distance)
            
            # Check for alerts
            if distance < self.config['thresholds']['min_safe_distance_cm']:
                self.send_alert("⚠️ You're too close to the screen! Move back.")
            
            if blink_rate < self.config['thresholds']['min_blinks_per_minute']:
                self.send_alert("👁️ Low blink rate detected. Remember to blink!")
            
            # Break reminder
            if time.time() - self.last_break_reminder > self.config['alerts']['break_reminder_minutes'] * 60:
                self.send_alert("☕ Time for a break! Rest your eyes.")
                self.last_break_reminder = time.time()
            
            # Draw landmarks on frame
            if self.config['display']['show_webcam_feed']:
                for landmark in face_landmarks.landmark:
                    x = int(landmark.x * w)
                    y = int(landmark.y * h)
                    cv2.circle(annotated_frame, (x, y), 1, (0, 255, 0), -1)
                
                # Draw distance and metrics
                cv2.putText(annotated_frame, f"Distance: {distance:.1f}cm", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                cv2.putText(annotated_frame, f"Blinks/min: {blink_rate:.0f}", 
                           (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                cv2.putText(annotated_frame, f"Health: {health_score:.0f}%", 
                           (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        return metrics, annotated_frame
    
    def cleanup(self):
        """Release resources."""
        self.cap.release()
        cv2.destroyAllWindows()


class PopupNotification:
    """Custom popup notification system (Dynamic Island style)."""
    
    def __init__(self, parent):
        self.parent = parent
        self.popup_window = None
    
    def show(self, message, duration=3000, bg_color="#4CAF50", fg_color="white"):
        """Show a popup notification that auto-disappears."""
        # Close existing popup if any
        if self.popup_window:
            try:
                self.popup_window.destroy()
            except:
                pass
        
        # Create new popup window
        self.popup_window = tk.Toplevel(self.parent)
        self.popup_window.overrideredirect(True)  # Remove window decorations
        
        # Create label with message
        label = tk.Label(
            self.popup_window,
            text=message,
            font=("Arial", 12, "bold"),
            bg=bg_color,
            fg=fg_color,
            padx=30,
            pady=15,
            relief="raised",
            borderwidth=3
        )
        label.pack()
        
        # Position at top center of screen
        self.popup_window.update_idletasks()
        width = self.popup_window.winfo_width()
        height = self.popup_window.winfo_height()
        screen_width = self.popup_window.winfo_screenwidth()
        x = (screen_width - width) // 2
        y = 50  # 50 pixels from top
        self.popup_window.geometry(f"+{x}+{y}")
        
        # Make it stay on top
        self.popup_window.attributes("-topmost", True)
        
        # Auto-close after duration
        self.popup_window.after(duration, lambda: self._close_popup())
    
    def _close_popup(self):
        """Close the popup window."""
        if self.popup_window:
            try:
                self.popup_window.destroy()
                self.popup_window = None
            except:
                pass


class AdaptiveLearning:
    """Adaptive learning system that learns user patterns and preferences."""
    
    def __init__(self, data_file="logs/adaptive_learning.json"):
        self.data_file = data_file
        self.history = {
            'distances': deque(maxlen=1000),  # Last 1000 distance measurements
            'sessions': [],
            'alert_responses': {'complied': 0, 'ignored': 0},
            'optimal_distance': None,
            'optimal_break_interval': 20,  # minutes
            'total_sessions': 0,
            'total_screen_time': 0,
            'compliance_score': 100
        }
        self._load_data()
    
    def _load_data(self):
        """Load learning data from file."""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r') as f:
                    data = json.load(f)
                    # Convert distances list back to deque
                    if 'distances' in data:
                        self.history['distances'] = deque(data['distances'], maxlen=1000)
                        del data['distances']
                    self.history.update(data)
            except Exception as e:
                print(f"Could not load adaptive learning data: {e}")
    
    def _save_data(self):
        """Save learning data to file."""
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
        try:
            data = self.history.copy()
            data['distances'] = list(self.history['distances'])
            with open(self.data_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Could not save adaptive learning data: {e}")
    
    def record_distance(self, distance: float):
        """Record a distance measurement."""
        if 20 < distance < 200:  # Reasonable range
            self.history['distances'].append(distance)
    
    def record_session(self, duration_minutes: float, avg_distance: float, breaks_taken: int):
        """Record a completed session."""
        session = {
            'date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'duration': duration_minutes,
            'avg_distance': avg_distance,
            'breaks_taken': breaks_taken
        }
        self.history['sessions'].append(session)
        self.history['total_sessions'] += 1
        self.history['total_screen_time'] += duration_minutes
        
        # Keep only last 30 sessions
        if len(self.history['sessions']) > 30:
            self.history['sessions'] = self.history['sessions'][-30:]
        
        self._update_patterns()
        self._save_data()
    
    def record_alert_response(self, complied: bool):
        """Record whether user complied with an alert."""
        if complied:
            self.history['alert_responses']['complied'] += 1
        else:
            self.history['alert_responses']['ignored'] += 1
        
        # Update compliance score
        total = self.history['alert_responses']['complied'] + self.history['alert_responses']['ignored']
        if total > 0:
            self.history['compliance_score'] = int(
                (self.history['alert_responses']['complied'] / total) * 100
            )
        self._save_data()
    
    def _update_patterns(self):
        """Update learned patterns based on collected data."""
        # Calculate optimal distance (mode of most common distance range)
        if len(self.history['distances']) > 20:
            distances = list(self.history['distances'])
            self.history['optimal_distance'] = np.median(distances)
        
        # Adjust break interval based on session patterns
        if len(self.history['sessions']) >= 3:
            recent_sessions = self.history['sessions'][-10:]
            avg_duration = np.mean([s['duration'] for s in recent_sessions])
            
            # If sessions are short, suggest shorter breaks
            if avg_duration < 30:
                self.history['optimal_break_interval'] = 15
            elif avg_duration > 90:
                self.history['optimal_break_interval'] = 25
            else:
                self.history['optimal_break_interval'] = 20
    
    def get_insights(self) -> Dict:
        """Get learning insights for display."""
        insights = {
            'total_sessions': self.history['total_sessions'],
            'total_hours': self.history['total_screen_time'] / 60,
            'optimal_distance': self.history['optimal_distance'],
            'optimal_break_interval': self.history['optimal_break_interval'],
            'compliance_score': self.history['compliance_score'],
            'avg_distance': np.mean(list(self.history['distances'])) if self.history['distances'] else None
        }
        return insights


class PrescriptionAdjustment:
    """Adjust screen/display based on eye test prescription data (SAFE - reverts on close)."""
    
    def __init__(self):
        self.prescription_data = None
        self.adjustments_active = False
        self.original_settings = {
            'system_dpi': None,
            'font_scale': 1.0,
            'color_mode': 'normal'
        }
        self.current_adjustments = {
            'zoom_level': 1.0,
            'font_scale': 1.0,
            'color_filter': None,
            'contrast': 1.0,
            'sharpness': 1.0
        }
        self._save_original_settings()
    
    def _save_original_settings(self):
        """Save original system settings to restore later."""
        try:
            # Get current DPI (Windows)
            user32 = ctypes.windll.user32
            user32.SetProcessDPIAware()
            self.original_settings['system_dpi'] = user32.GetDpiForSystem()
        except:
            self.original_settings['system_dpi'] = 96  # Default
    
    def load_latest_prescription(self):
        """Load the latest eye test results from history."""
        history_file = "logs/eye_test_history.json"
        if not os.path.exists(history_file):
            print("No eye test history found. Please complete eye tests first.")
            return None
        
        try:
            with open(history_file, 'r') as f:
                history = json.load(f)
            
            if not history:
                return None
            
            # Get most recent test
            latest_test = history[-1]
            self.prescription_data = latest_test['results']
            
            print(f"\n{'='*60}")
            print("📋 PRESCRIPTION DATA LOADED")
            print(f"{'='*60}")
            print(f"Test Date: {latest_test['timestamp']}")
            print(f"Distance Vision: {self.prescription_data.get('distance_vision', 'N/A')}")
            print(f"Near Vision: {self.prescription_data.get('near_vision', 'N/A')}")
            print(f"Nearsightedness Score: {self.prescription_data.get('nearsightedness_score', 0)}/100")
            print(f"Farsightedness Score: {self.prescription_data.get('farsightedness_score', 0)}/100")
            print(f"Color Vision: {self.prescription_data.get('color_vision', 'N/A')}")
            print(f"{'='*60}\n")
            
            return self.prescription_data
        
        except Exception as e:
            print(f"Error loading prescription data: {e}")
            return None
    
    def calculate_adjustments(self):
        """Calculate necessary adjustments based on prescription."""
        if not self.prescription_data:
            return
        
        myopia_score = self.prescription_data.get('nearsightedness_score', 0)
        hyperopia_score = self.prescription_data.get('farsightedness_score', 0)
        color_vision = self.prescription_data.get('color_vision', 'normal')
        astigmatism = self.prescription_data.get('astigmatism', 'yes')
        
        # Zoom/Font adjustments based on vision scores
        if myopia_score > 40:
            # Nearsighted - increase size for clarity
            self.current_adjustments['zoom_level'] = 1.0 + (myopia_score / 200)  # 1.2x to 1.5x
            self.current_adjustments['font_scale'] = 1.0 + (myopia_score / 150)
            print(f"🔍 Nearsightedness detected - Zoom: {self.current_adjustments['zoom_level']:.2f}x")
        
        if hyperopia_score > 40:
            # Farsighted - increase near text size
            self.current_adjustments['font_scale'] = 1.0 + (hyperopia_score / 100)
            print(f"📖 Farsightedness detected - Font scale: {self.current_adjustments['font_scale']:.2f}x")
        
        # Color vision adjustments
        if color_vision in ['moderate_deficiency', 'significant_deficiency']:
            color_type = self.prescription_data.get('color_vision_type', 'general')
            
            if 'red_green' in color_type:
                self.current_adjustments['color_filter'] = 'deuteranopia'  # Red-green
                print("🎨 Red-Green color blindness - Applying filter")
            elif 'blue_yellow' in color_type:
                self.current_adjustments['color_filter'] = 'tritanopia'  # Blue-yellow
                print("🎨 Blue-Yellow color blindness - Applying filter")
            else:
                self.current_adjustments['color_filter'] = 'monochrome'
                print("🎨 Color deficiency - Applying monochrome filter")
        
        # Astigmatism adjustments
        if astigmatism == 'no':
            # Reduce sharpness slightly to reduce blur perception
            self.current_adjustments['sharpness'] = 0.8
            self.current_adjustments['contrast'] = 0.9
            print("🎯 Astigmatism detected - Reducing sharpness/contrast")
    
    def apply_to_image(self, image):
        """Apply prescription adjustments to an image (for camera feed, etc)."""
        if not self.adjustments_active or image is None:
            return image
        
        try:
            # Convert numpy array to PIL Image
            if isinstance(image, np.ndarray):
                pil_image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            else:
                pil_image = image
            
            # Apply zoom/scale
            if self.current_adjustments['zoom_level'] != 1.0:
                width, height = pil_image.size
                new_width = int(width * self.current_adjustments['zoom_level'])
                new_height = int(height * self.current_adjustments['zoom_level'])
                pil_image = pil_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
                # Crop to original size (center)
                left = (new_width - width) // 2
                top = (new_height - height) // 2
                pil_image = pil_image.crop((left, top, left + width, top + height))
            
            # Apply color filters for color blindness
            if self.current_adjustments['color_filter']:
                pil_image = self._apply_colorblind_filter(pil_image)
            
            # Apply contrast adjustment
            if self.current_adjustments['contrast'] != 1.0:
                enhancer = ImageEnhance.Contrast(pil_image)
                pil_image = enhancer.enhance(self.current_adjustments['contrast'])
            
            # Apply sharpness adjustment
            if self.current_adjustments['sharpness'] != 1.0:
                if self.current_adjustments['sharpness'] < 1.0:
                    # Blur for astigmatism
                    pil_image = pil_image.filter(ImageFilter.GaussianBlur(radius=0.5))
                else:
                    enhancer = ImageEnhance.Sharpness(pil_image)
                    pil_image = enhancer.enhance(self.current_adjustments['sharpness'])
            
            # Convert back to numpy array if needed
            if isinstance(image, np.ndarray):
                return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
            return pil_image
        
        except Exception as e:
            print(f"Error applying prescription adjustments: {e}")
            return image
    
    def _apply_colorblind_filter(self, image):
        """Apply colorblind-friendly filter to image."""
        img_array = np.array(image)
        
        if self.current_adjustments['color_filter'] == 'deuteranopia':
            # Red-green colorblind (most common)
            # Simulate deuteranopia correction
            r, g, b = img_array[:,:,0], img_array[:,:,1], img_array[:,:,2]
            
            # Apply transformation matrix for deuteranopia simulation
            new_r = 0.625 * r + 0.375 * g
            new_g = 0.7 * g + 0.3 * r
            new_b = b
            
            img_array = np.stack([new_r, new_g, new_b], axis=2).astype(np.uint8)
        
        elif self.current_adjustments['color_filter'] == 'tritanopia':
            # Blue-yellow colorblind
            r, g, b = img_array[:,:,0], img_array[:,:,1], img_array[:,:,2]
            
            new_r = r
            new_g = g
            new_b = 0.95 * b + 0.05 * r
            
            img_array = np.stack([new_r, new_g, new_b], axis=2).astype(np.uint8)
        
        elif self.current_adjustments['color_filter'] == 'monochrome':
            # Convert to high-contrast grayscale
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            img_array = cv2.cvtColor(gray, cv2.COLOR_GRAY2RGB)
        
        return Image.fromarray(img_array)
    
    def enable_adjustments(self):
        """Enable prescription-based adjustments."""
        if not self.prescription_data:
            if not self.load_latest_prescription():
                print("❌ Cannot enable adjustments - no prescription data available")
                return False
        
        self.calculate_adjustments()
        self.adjustments_active = True
        print("✅ Prescription adjustments ENABLED")
        return True
    
    def disable_adjustments(self):
        """Disable prescription-based adjustments."""
        self.adjustments_active = False
        print("🔄 Prescription adjustments DISABLED")
    
    def restore_original_settings(self):
        """Restore all original system settings (CRITICAL - called on exit)."""
        print("\n" + "="*60)
        print("🔄 RESTORING ORIGINAL SYSTEM SETTINGS...")
        print("="*60)
        
        # Reset adjustments
        self.adjustments_active = False
        self.current_adjustments = {
            'zoom_level': 1.0,
            'font_scale': 1.0,
            'color_filter': None,
            'contrast': 1.0,
            'sharpness': 1.0
        }
        
        print("✅ All prescription adjustments reset to defaults")
        print("✅ System settings restored - Safe to close")
        print("="*60 + "\n")
    
    def get_adjustment_summary(self):
        """Get summary of current adjustments for display."""
        if not self.adjustments_active:
            return "Prescription adjustments: DISABLED"
        
        summary = []
        summary.append("Prescription adjustments: ACTIVE")
        
        if self.current_adjustments['zoom_level'] != 1.0:
            summary.append(f"  • Zoom: {self.current_adjustments['zoom_level']:.2f}x")
        
        if self.current_adjustments['font_scale'] != 1.0:
            summary.append(f"  • Font Scale: {self.current_adjustments['font_scale']:.2f}x")
        
        if self.current_adjustments['color_filter']:
            summary.append(f"  • Color Filter: {self.current_adjustments['color_filter']}")
        
        if self.current_adjustments['contrast'] != 1.0:
            summary.append(f"  • Contrast: {self.current_adjustments['contrast']:.2f}x")
        
        if self.current_adjustments['sharpness'] != 1.0:
            summary.append(f"  • Sharpness: {self.current_adjustments['sharpness']:.2f}x")
        
        return "\n".join(summary)


class EyeTestModule:
    """AI-Optometrist eye test module with vision testing capabilities."""
    
    def __init__(self, parent):
        self.parent = parent
        self.window = None
        self.test_results = {
            'distance_vision': None,
            'near_vision': None,
            'astigmatism': None,
            'color_vision': None,
            'nearsightedness_score': None,
            'farsightedness_score': None
        }
        self.history_file = "logs/eye_test_history.json"
        self._load_history()
    
    def _load_history(self):
        """Load test history from file."""
        self.test_history = []
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r') as f:
                    self.test_history = json.load(f)
            except Exception as e:
                print(f"Could not load eye test history: {e}")
    
    def _save_test_results(self):
        """Save test results to history."""
        os.makedirs(os.path.dirname(self.history_file), exist_ok=True)
        
        test_record = {
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'results': self.test_results.copy()
        }
        
        self.test_history.append(test_record)
        
        # Keep only last 50 tests
        if len(self.test_history) > 50:
            self.test_history = self.test_history[-50:]
        
        try:
            with open(self.history_file, 'w') as f:
                json.dump(self.test_history, f, indent=2)
            print(f"✓ Eye test results saved to {self.history_file}")
        except Exception as e:
            print(f"Could not save eye test history: {e}")
    
    def open(self):
        """Open the eye test window."""
        if self.window:
            self.window.lift()
            return
        
        self.window = tk.Toplevel(self.parent)
        self.window.title("AANKH - AI Optometrist Eye Test")
        self.window.geometry("800x600")
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        
        # Title
        title = tk.Label(
            self.window,
            text="👁️ AI-Optometrist Eye Test",
            font=("Arial", 20, "bold"),
            fg="#2196F3"
        )
        title.pack(pady=20)
        
        # Instructions
        instructions = tk.Label(
            self.window,
            text="Select a test below to check your vision health.\nSit at arm's length from the screen for best results.",
            font=("Arial", 11),
            fg="gray"
        )
        instructions.pack(pady=10)
        
        # Test buttons
        tests_frame = tk.Frame(self.window)
        tests_frame.pack(pady=20)
        
        # Distance Vision Test (Snellen Chart)
        btn1 = tk.Button(
            tests_frame,
            text="📏 Distance Vision Test\n(Snellen Chart)",
            command=self.distance_vision_test,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 12),
            width=25,
            height=3
        )
        btn1.grid(row=0, column=0, padx=10, pady=10)
        
        # Astigmatism Test
        btn2 = tk.Button(
            tests_frame,
            text="🎯 Astigmatism Test\n(Radial Lines)",
            command=self.astigmatism_test,
            bg="#FF9800",
            fg="white",
            font=("Arial", 12),
            width=25,
            height=3
        )
        btn2.grid(row=0, column=1, padx=10, pady=10)
        
        # Color Blindness Test
        btn3 = tk.Button(
            tests_frame,
            text="🌈 Color Vision Test\n(Ishihara Style)",
            command=self.color_vision_test,
            bg="#9C27B0",
            fg="white",
            font=("Arial", 12),
            width=25,
            height=3
        )
        btn3.grid(row=1, column=0, padx=10, pady=10)
        
        # Near Vision Test
        btn4 = tk.Button(
            tests_frame,
            text="📖 Near Vision Test\n(Reading Text)",
            command=self.near_vision_test,
            bg="#2196F3",
            fg="white",
            font=("Arial", 12),
            width=25,
            height=3
        )
        btn4.grid(row=1, column=1, padx=10, pady=10)
        
        # Results Display
        self.results_frame = ttk.LabelFrame(self.window, text="Test Results & Recommendations", padding=20)
        self.results_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        self.results_text = tk.Text(
            self.results_frame,
            height=10,
            font=("Arial", 10),
            wrap="word",
            state="disabled"
        )
        self.results_text.pack(fill="both", expand=True)
        
        self._display_initial_message()
    
    def _display_initial_message(self):
        """Display initial welcome message."""
        message = """Welcome to the AI-Optometrist Eye Test Module!

This tool provides basic vision screening tests. It is NOT a replacement for professional eye care.

Take the tests above to check your:
• Distance vision clarity
• Astigmatism (blurred or distorted vision)
• Color vision
• Near vision (reading ability)

After completing tests, you'll receive AI-powered recommendations."""
        
        self.results_text.config(state="normal")
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(1.0, message)
        self.results_text.config(state="disabled")
    
    def distance_vision_test(self):
        """Enhanced Snellen chart test for distance vision (tests for nearsightedness)."""
        test_window = tk.Toplevel(self.window)
        test_window.title("Distance Vision Test - Nearsightedness Check")
        test_window.geometry("700x650")
        
        tk.Label(
            test_window,
            text="📏 Distance Vision Test (Nearsightedness/Myopia Check)",
            font=("Arial", 16, "bold"),
            fg="#4CAF50"
        ).pack(pady=15)
        
        tk.Label(
            test_window,
            text="Sit at arm's length from screen. Cover one eye, read the smallest line you can see clearly.",
            font=("Arial", 11),
            fg="gray",
            wraplength=600
        ).pack(pady=5)
        
        # Enhanced Snellen-style letters at different sizes
        snellen_lines = [
            ("E", 90, "20/200", "Severe myopia"),
            ("F P", 70, "20/100", "Moderate-severe myopia"),
            ("T O Z", 50, "20/70", "Moderate myopia"),
            ("L P E D", 38, "20/50", "Mild-moderate myopia"),
            ("P E C F D", 28, "20/40", "Mild myopia"),
            ("E D F C Z P", 22, "20/30", "Slight myopia"),
            ("F E L O P Z D", 18, "20/25", "Near normal"),
            ("D E F P O T E C", 15, "20/20", "Normal vision"),
            ("P E Z O L C F T D", 12, "20/15", "Better than normal")
        ]
        
        # Canvas with border
        canvas_frame = tk.Frame(test_window, relief="solid", borderwidth=2)
        canvas_frame.pack(pady=10)
        canvas = tk.Canvas(canvas_frame, width=650, height=350, bg="white")
        canvas.pack()
        
        y_pos = 25
        for letters, size, acuity, condition in snellen_lines:
            canvas.create_text(325, y_pos, text=letters, font=("Courier", size, "bold"), fill="black")
            canvas.create_text(600, y_pos, text=acuity, font=("Arial", 9), fill="gray")
            y_pos += size + 8
        
        tk.Label(
            test_window,
            text="Select the smallest line you can read clearly:",
            font=("Arial", 12, "bold")
        ).pack(pady=10)
        
        result_var = tk.StringVar(value="20/20")
        
        # Radio buttons for all levels
        radio_frame = tk.Frame(test_window)
        radio_frame.pack()
        
        for letters, size, acuity, condition in snellen_lines[-7:]:
            rb = tk.Radiobutton(
                radio_frame,
                text=f"{acuity} - {condition}",
                variable=result_var,
                value=acuity,
                font=("Arial", 10)
            )
            rb.pack(anchor="w", padx=20)
        
        def save_result():
            acuity = result_var.get()
            self.test_results['distance_vision'] = acuity
            
            # Calculate nearsightedness score (0-100, higher = worse)
            acuity_scores = {
                "20/15": 0, "20/20": 10, "20/25": 20, "20/30": 30,
                "20/40": 50, "20/50": 60, "20/70": 75, "20/100": 85, "20/200": 95
            }
            self.test_results['nearsightedness_score'] = acuity_scores.get(acuity, 50)
            
            self._analyze_results()
            test_window.destroy()
        
        tk.Button(
            test_window,
            text="Save Result & Continue",
            command=save_result,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 12, "bold"),
            padx=25,
            pady=8
        ).pack(pady=15)
    
    def astigmatism_test(self):
        """Astigmatism test with radial lines."""
        test_window = tk.Toplevel(self.window)
        test_window.title("Astigmatism Test")
        test_window.geometry("600x600")
        
        tk.Label(
            test_window,
            text="Do all lines appear equally dark and sharp?",
            font=("Arial", 14, "bold")
        ).pack(pady=20)
        
        # Draw radial astigmatism test pattern
        canvas = tk.Canvas(test_window, width=400, height=400, bg="white")
        canvas.pack(pady=10)
        
        center_x, center_y = 200, 200
        radius = 150
        
        # Draw 12 radial lines (like clock positions)
        for angle in range(0, 360, 15):
            rad = np.radians(angle)
            x1 = center_x + 40 * np.cos(rad)
            y1 = center_y + 40 * np.sin(rad)
            x2 = center_x + radius * np.cos(rad)
            y2 = center_y + radius * np.sin(rad)
            canvas.create_line(x1, y1, x2, y2, width=3, fill="black")
        
        result_var = tk.StringVar(value="yes")
        
        tk.Radiobutton(
            test_window,
            text="Yes - All lines look the same",
            variable=result_var,
            value="yes",
            font=("Arial", 11)
        ).pack()
        
        tk.Radiobutton(
            test_window,
            text="No - Some lines are darker/blurrier than others",
            variable=result_var,
            value="no",
            font=("Arial", 11)
        ).pack()
        
        def save_result():
            result = result_var.get()
            self.test_results['astigmatism'] = result
            self._analyze_results()
            test_window.destroy()
        
        tk.Button(
            test_window,
            text="Save Result",
            command=save_result,
            bg="#FF9800",
            fg="white",
            font=("Arial", 11),
            padx=20,
            pady=5
        ).pack(pady=20)
    
    def color_vision_test(self):
        """Improved color blindness test with multiple Ishihara-style plates."""
        test_window = tk.Toplevel(self.window)
        test_window.title("Color Vision Test")
        test_window.geometry("700x650")
        
        # Test state
        self.current_plate = 0
        self.color_test_scores = []
        
        # Define multiple test plates with different color combinations
        self.test_plates = [
            {
                'number': '12',
                'bg_colors': ['#7CB342', '#9CCC65', '#AED581', '#C5E1A5', '#8BC34A'],
                'fg_colors': ['#EF5350', '#E57373', '#EF9A9A', '#F44336', '#E53935'],
                'type': 'Red-Green',
                'description': 'Plate 1: Normal vision should see 12'
            },
            {
                'number': '8',
                'bg_colors': ['#66BB6A', '#81C784', '#A5D6A7', '#4CAF50', '#66BB6A'],
                'fg_colors': ['#FF7043', '#FF8A65', '#FFAB91', '#FF5722', '#F4511E'],
                'type': 'Red-Green',
                'description': 'Plate 2: Normal vision should see 8'
            },
            {
                'number': '6',
                'bg_colors': ['#FFA726', '#FFB74D', '#FFCC80', '#FF9800', '#FB8C00'],
                'fg_colors': ['#7E57C2', '#9575CD', '#B39DDB', '#673AB7', '#5E35B1'],
                'type': 'Blue-Yellow',
                'description': 'Plate 3: Normal vision should see 6'
            },
            {
                'number': '45',
                'bg_colors': ['#26A69A', '#4DB6AC', '#80CBC4', '#009688', '#00897B'],
                'fg_colors': ['#EC407A', '#F06292', '#F48FB1', '#E91E63', '#D81B60'],
                'type': 'Red-Green',
                'description': 'Plate 4: Normal vision should see 45'
            }
        ]
        
        # Title and instructions
        self.plate_title = tk.Label(
            test_window,
            text="Color Vision Test - Multiple Plates",
            font=("Arial", 16, "bold"),
            fg="#9C27B0"
        )
        self.plate_title.pack(pady=10)
        
        self.plate_instruction = tk.Label(
            test_window,
            text="",
            font=("Arial", 11),
            fg="gray"
        )
        self.plate_instruction.pack(pady=5)
        
        # Canvas for displaying plate
        self.color_canvas = tk.Canvas(test_window, width=350, height=350, bg="white", relief="solid", borderwidth=2)
        self.color_canvas.pack(pady=15)
        
        # Input area
        input_frame = tk.Frame(test_window)
        input_frame.pack(pady=10)
        
        tk.Label(
            input_frame,
            text="What number(s) do you see?",
            font=("Arial", 12, "bold")
        ).pack()
        
        self.color_entry = tk.Entry(input_frame, font=("Arial", 16), width=8, justify="center")
        self.color_entry.pack(pady=5)
        self.color_entry.bind('<Return>', lambda e: next_plate())
        
        # Buttons
        btn_frame = tk.Frame(test_window)
        btn_frame.pack(pady=10)
        
        def next_plate():
            # Record answer
            answer = self.color_entry.get().strip()
            correct = self.test_plates[self.current_plate]['number']
            
            is_correct = (answer == correct)
            self.color_test_scores.append({
                'plate': self.current_plate + 1,
                'type': self.test_plates[self.current_plate]['type'],
                'answer': answer,
                'correct': correct,
                'is_correct': is_correct
            })
            
            # Move to next plate
            self.current_plate += 1
            
            if self.current_plate < len(self.test_plates):
                self.color_entry.delete(0, tk.END)
                self._draw_color_plate()
            else:
                # All plates done, analyze results
                self._analyze_color_results()
                test_window.destroy()
        
        def skip_plate():
            # Record as skipped/unseen
            self.color_test_scores.append({
                'plate': self.current_plate + 1,
                'type': self.test_plates[self.current_plate]['type'],
                'answer': 'skipped',
                'correct': self.test_plates[self.current_plate]['number'],
                'is_correct': False
            })
            
            self.current_plate += 1
            
            if self.current_plate < len(self.test_plates):
                self.color_entry.delete(0, tk.END)
                self._draw_color_plate()
            else:
                self._analyze_color_results()
                test_window.destroy()
        
        tk.Button(
            btn_frame,
            text="Next Plate →",
            command=next_plate,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 11, "bold"),
            padx=15,
            pady=5
        ).pack(side="left", padx=5)
        
        tk.Button(
            btn_frame,
            text="Can't See Number",
            command=skip_plate,
            bg="#FF9800",
            fg="white",
            font=("Arial", 11),
            padx=15,
            pady=5
        ).pack(side="left", padx=5)
        
        # Store window reference and draw first plate
        self.color_test_window = test_window
        self._draw_color_plate()
    
    def _draw_color_plate(self):
        """Draw a single Ishihara-style color plate."""
        plate = self.test_plates[self.current_plate]
        
        # Update instruction
        self.plate_instruction.config(
            text=f"{plate['description']} ({self.current_plate + 1}/{len(self.test_plates)})"
        )
        
        # Clear canvas
        self.color_canvas.delete("all")
        
        # Draw circle background
        self.color_canvas.create_oval(25, 25, 325, 325, fill="#f0f0f0", outline="gray", width=2)
        
        # Background dots (random placement)
        random.seed(self.current_plate * 100)  # Consistent per plate
        for _ in range(180):
            x = random.randint(40, 310)
            y = random.randint(40, 310)
            # Only place if within circle
            dist = ((x - 175)**2 + (y - 175)**2)**0.5
            if dist < 145:
                size = random.randint(10, 18)
                color = random.choice(plate['bg_colors'])
                self.color_canvas.create_oval(x, y, x+size, y+size, fill=color, outline=color)
        
        # Draw number in foreground color
        self._draw_number_pattern(plate['number'], plate['fg_colors'])
        
        # Reset random seed
        random.seed()
    
    def _draw_number_pattern(self, number, colors):
        """Draw number using colored dots."""
        # Patterns for drawing numbers (simplified dot positions)
        number_patterns = {
            '1': [(175, y) for y in range(80, 270, 15)],
            '2': [(x, 90) for x in range(130, 220, 12)] +
                 [(210, y) for y in range(90, 175, 12)] +
                 [(x, 175) for x in range(130, 220, 12)] +
                 [(140, y) for y in range(175, 260, 12)] +
                 [(x, 260) for x in range(130, 220, 12)],
            '4': [(140, y) for y in range(80, 175, 12)] +
                 [(x, 165) for x in range(140, 220, 12)] +
                 [(210, y) for y in range(80, 270, 12)],
            '5': [(x, 90) for x in range(130, 220, 12)] +
                 [(140, y) for y in range(90, 175, 12)] +
                 [(x, 175) for x in range(130, 220, 12)] +
                 [(210, y) for y in range(175, 260, 12)] +
                 [(x, 260) for x in range(130, 220, 12)],
            '6': [(x, 90) for x in range(140, 220, 12)] +
                 [(140, y) for y in range(90, 260, 12)] +
                 [(x, 175) for x in range(140, 210, 12)] +
                 [(x, 260) for x in range(140, 210, 12)] +
                 [(210, y) for y in range(175, 260, 12)],
            '8': [(x, 90) for x in range(140, 210, 12)] +
                 [(x, 175) for x in range(140, 210, 12)] +
                 [(x, 260) for x in range(140, 210, 12)] +
                 [(140, y) for y in range(90, 270, 12)] +
                 [(210, y) for y in range(90, 270, 12)],
        }
        
        # Draw multi-digit numbers
        if len(number) == 1:
            points = number_patterns.get(number, [])
        elif number == '12':
            # Draw 1 on left, 2 on right
            points = [(x-30, y) for x, y in number_patterns['1']] + \
                     [(x+30, y) for x, y in number_patterns['2']]
        elif number == '45':
            # Draw 4 on left, 5 on right
            points = [(x-30, y) for x, y in number_patterns['4']] + \
                     [(x+30, y) for x, y in number_patterns['5']]
        else:
            points = []
        
        # Draw dots at pattern points
        for x, y in points:
            dist = ((x - 175)**2 + (y - 175)**2)**0.5
            if dist < 140:  # Within circle
                size = random.randint(10, 16)
                color = random.choice(colors)
                self.color_canvas.create_oval(x-size//2, y-size//2, 
                                              x+size//2, y+size//2, 
                                              fill=color, outline=color)
    
    def _analyze_color_results(self):
        """Analyze color vision test results."""
        correct_count = sum(1 for score in self.color_test_scores if score['is_correct'])
        total_plates = len(self.color_test_scores)
        
        # Determine color vision status
        if correct_count == total_plates:
            self.test_results['color_vision'] = "normal"
        elif correct_count >= total_plates * 0.75:
            self.test_results['color_vision'] = "mild_deficiency"
        elif correct_count >= total_plates * 0.5:
            self.test_results['color_vision'] = "moderate_deficiency"
        else:
            self.test_results['color_vision'] = "significant_deficiency"
        
        # Determine type of deficiency
        rg_errors = sum(1 for s in self.color_test_scores 
                       if not s['is_correct'] and s['type'] == 'Red-Green')
        by_errors = sum(1 for s in self.color_test_scores 
                       if not s['is_correct'] and s['type'] == 'Blue-Yellow')
        
        if rg_errors > by_errors:
            self.test_results['color_vision_type'] = "possible_red_green"
        elif by_errors > rg_errors:
            self.test_results['color_vision_type'] = "possible_blue_yellow"
        else:
            self.test_results['color_vision_type'] = "general"
        
        self.test_results['color_vision_score'] = f"{correct_count}/{total_plates}"
        
        self._analyze_results()
    
    def near_vision_test(self):
        """Enhanced near vision test (tests for farsightedness/presbyopia)."""
        test_window = tk.Toplevel(self.window)
        test_window.title("Near Vision Test - Farsightedness Check")
        test_window.geometry("700x700")
        
        tk.Label(
            test_window,
            text="📖 Near Vision Test (Farsightedness/Hyperopia/Presbyopia Check)",
            font=("Arial", 16, "bold"),
            fg="#2196F3"
        ).pack(pady=15)
        
        tk.Label(
            test_window,
            text="Hold screen at normal reading distance (30-40cm). Read the smallest text clearly.",
            font=("Arial", 11),
            fg="gray",
            wraplength=600
        ).pack(pady=5)
        
        # Enhanced text sizes with sample paragraphs
        text_samples = [
            ("Jaeger 11 (Newspaper)", 20, "This is large print text, easy to read.", "Normal"),
            ("Jaeger 7 (Book)", 16, "This is standard book print size text.", "Normal"),
            ("Jaeger 5 (Magazine)", 12, "This is typical magazine text size for reading.", "Normal"),
            ("Jaeger 3 (Small print)", 10, "This is small print like labels or fine text.", "Good near vision"),
            ("Jaeger 2 (Fine print)", 8, "This is very fine print similar to contracts or medicine labels.", "Excellent"),
            ("Jaeger 1 (Tiny print)", 6, "Extremely fine print that most people struggle to read clearly.", "Exceptional")
        ]
        
        # Canvas with samples
        canvas_frame = tk.Frame(test_window, relief="solid", borderwidth=2)
        canvas_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        samples_canvas = tk.Canvas(canvas_frame, bg="white", height=350)
        samples_canvas.pack(fill="both", expand=True, padx=10, pady=10)
        
        y_pos = 20
        for label, size, text, condition in text_samples:
            samples_canvas.create_text(10, y_pos, text=label, font=("Arial", 9, "bold"), 
                                      fill="blue", anchor="w")
            y_pos += 15
            samples_canvas.create_text(10, y_pos, text=text, font=("Arial", size), 
                                      fill="black", anchor="w")
            y_pos += size + 20
        
        tk.Label(
            test_window,
            text="What's the smallest text size you can read comfortably?",
            font=("Arial", 12, "bold")
        ).pack(pady=10)
        
        result_var = tk.StringVar(value="12pt")
        
        # Radio buttons for all sizes
        radio_frame = tk.Frame(test_window)
        radio_frame.pack()
        
        size_options = [
            ("6pt - Jaeger 1 (Exceptional near vision)", "6pt", 0),
            ("8pt - Jaeger 2 (Excellent near vision)", "8pt", 10),
            ("10pt - Jaeger 3 (Good near vision)", "10pt", 20),
            ("12pt - Jaeger 5 (Normal vision)", "12pt", 30),
            ("16pt - Jaeger 7 (Slight difficulty)", "16pt", 50),
            ("20pt - Jaeger 11 (Moderate farsightedness)", "20pt", 70)
        ]
        
        for label, value, score in size_options:
            tk.Radiobutton(
                radio_frame,
                text=label,
                variable=result_var,
                value=value,
                font=("Arial", 10)
            ).pack(anchor="w", padx=20)
        
        def save_result():
            size = result_var.get()
            self.test_results['near_vision'] = size
            
            # Calculate farsightedness score (0-100, higher = worse)
            farsightedness_scores = {
                "6pt": 0, "8pt": 10, "10pt": 20, "12pt": 30, "16pt": 50, "20pt": 70
            }
            self.test_results['farsightedness_score'] = farsightedness_scores.get(size, 30)
            
            # Save all results to history
            self._save_test_results()
            self._analyze_results()
            test_window.destroy()
        
        tk.Button(
            test_window,
            text="Save Result & Finish Tests",
            command=save_result,
            bg="#2196F3",
            fg="white",
            font=("Arial", 12, "bold"),
            padx=25,
            pady=8
        ).pack(pady=15)
    
    def _analyze_results(self):
        """Analyze test results and provide AI recommendations."""
        recommendations = []
        recommendations.append("=== AI-Optometrist Analysis ===\n")
        
        # Distance vision analysis
        if self.test_results['distance_vision']:
            acuity = self.test_results['distance_vision']
            myopia_score = self.test_results.get('nearsightedness_score', 0)
            recommendations.append(f"📏 Distance Vision: {acuity} (Nearsightedness Score: {myopia_score}/100)")
            
            if acuity in ["20/15", "20/20"]:
                recommendations.append("   ✓ Excellent distance vision - No nearsightedness detected")
            elif acuity in ["20/25", "20/30"]:
                recommendations.append("   ↔ Slight vision reduction - Mild nearsightedness possible")
                recommendations.append("   → May need glasses for distance tasks (driving, TV)")
            elif acuity in ["20/40", "20/50"]:
                recommendations.append("   ⚠ Moderate nearsightedness (Myopia) detected")
                recommendations.append("   → Corrective lenses recommended for daily activities")
            else:
                recommendations.append("   ⚠⚠ Significant nearsightedness - Professional exam REQUIRED")
                recommendations.append("   → Glasses/contacts strongly recommended")
        
        # Astigmatism analysis
        if self.test_results['astigmatism']:
            result = self.test_results['astigmatism']
            recommendations.append(f"\n🎯 Astigmatism Test: {'Passed' if result == 'yes' else 'Possible Issue'}")
            
            if result == "no":
                recommendations.append("   ⚠ Some lines appear different - Possible astigmatism detected")
                recommendations.append("   → Recommendation: Schedule comprehensive eye exam")
            else:
                recommendations.append("   ✓ No astigmatism detected")
        
        # Color vision analysis
        if self.test_results['color_vision']:
            result = self.test_results['color_vision']
            score = self.test_results.get('color_vision_score', 'N/A')
            deficiency_type = self.test_results.get('color_vision_type', 'general')
            
            if result == "normal":
                recommendations.append(f"\n🌈 Color Vision: Normal (Score: {score})")
                recommendations.append("   ✓ All color plates identified correctly")
                recommendations.append("   ✓ No color vision deficiency detected")
            elif result == "mild_deficiency":
                recommendations.append(f"\n🌈 Color Vision: Mild Deficiency (Score: {score})")
                recommendations.append("   ⚠ Some difficulty with certain color combinations")
                if deficiency_type == "possible_red_green":
                    recommendations.append("   → Possible Red-Green color deficiency")
                elif deficiency_type == "possible_blue_yellow":
                    recommendations.append("   → Possible Blue-Yellow color deficiency")
                recommendations.append("   → Recommendation: Monitor, consider professional test if concerned")
            elif result == "moderate_deficiency":
                recommendations.append(f"\n🌈 Color Vision: Moderate Deficiency (Score: {score})")
                recommendations.append("   ⚠ Noticeable difficulty distinguishing certain colors")
                if deficiency_type == "possible_red_green":
                    recommendations.append("   → Likely Red-Green color deficiency (Protanopia/Deuteranopia)")
                elif deficiency_type == "possible_blue_yellow":
                    recommendations.append("   → Likely Blue-Yellow color deficiency (Tritanopia)")
                recommendations.append("   → Recommendation: Schedule comprehensive color vision test")
            else:  # significant_deficiency
                recommendations.append(f"\n🌈 Color Vision: Significant Deficiency (Score: {score})")
                recommendations.append("   ⚠⚠ Major difficulty with multiple color plates")
                if deficiency_type == "possible_red_green":
                    recommendations.append("   → Strong indication of Red-Green color blindness")
                elif deficiency_type == "possible_blue_yellow":
                    recommendations.append("   → Strong indication of Blue-Yellow color blindness")
                recommendations.append("   → Recommendation: URGENT - Consult eye care professional")
                recommendations.append("   → This may affect certain activities (driving, color-coding tasks)")
        
        # Near vision analysis
        if self.test_results['near_vision']:
            size = self.test_results['near_vision']
            hyperopia_score = self.test_results.get('farsightedness_score', 0)
            recommendations.append(f"\n📖 Near Vision: Can read {size} (Farsightedness Score: {hyperopia_score}/100)")
            
            if size in ["6pt", "8pt"]:
                recommendations.append("   ✓ Excellent near vision - No farsightedness/presbyopia")
            elif size in ["10pt", "12pt"]:
                recommendations.append("   ↔ Normal near vision - Typical for most people")
            elif size == "16pt":
                recommendations.append("   ⚠ Mild farsightedness or early presbyopia detected")
                recommendations.append("   → Reading glasses may help with close work")
                recommendations.append("   → Common in people over 40 (presbyopia)")
            else:  # 20pt
                recommendations.append("   ⚠⚠ Moderate to significant farsightedness detected")
                recommendations.append("   → Reading glasses STRONGLY recommended")
                recommendations.append("   → Schedule eye exam for proper prescription")
        
        # Overall recommendations
        recommendations.append("\n" + "="*50)
        recommendations.append("\n💡 Overall Recommendations:")
        
        # Check for prescription needs
        myopia_score = self.test_results.get('nearsightedness_score', 0)
        hyperopia_score = self.test_results.get('farsightedness_score', 0)
        
        if myopia_score > 30 and hyperopia_score > 30:
            recommendations.append("\n⚠️ DUAL VISION ISSUE DETECTED:")
            recommendations.append("• You may need bifocals or progressive lenses")
            recommendations.append("• Different prescriptions for distance and near vision")
            recommendations.append("• Schedule comprehensive eye exam ASAP")
        elif myopia_score > 40:
            recommendations.append("\n👓 PRESCRIPTION RECOMMENDATION:")
            recommendations.append(f"• Nearsightedness level: {myopia_score}/100")
            recommendations.append("• You likely need distance glasses or contacts")
            recommendations.append("• Useful for: Driving, TV, reading signs, classroom/meetings")
        elif hyperopia_score > 40:
            recommendations.append("\n👓 PRESCRIPTION RECOMMENDATION:")
            recommendations.append(f"• Farsightedness level: {hyperopia_score}/100")
            recommendations.append("• You likely need reading glasses")
            recommendations.append("• Useful for: Reading, phone/computer work, detailed tasks")
        
        any_issues = (
            (self.test_results.get('distance_vision') not in ["20/15", "20/20", "20/25", None]) or
            (self.test_results.get('astigmatism') == "no") or
            (self.test_results.get('color_vision') in ["moderate_deficiency", "significant_deficiency"]) or
            (self.test_results.get('near_vision') in ["16pt", "20pt"])
        )
        
        if any_issues:
            recommendations.append("• Schedule a comprehensive eye exam with an optometrist")
            recommendations.append("• Continue using AANKH to monitor eye health and screen distance")
            recommendations.append("• Take regular breaks (20-20-20 rule)")
        else:
            recommendations.append("• Your vision appears healthy!")
            recommendations.append("• Continue annual eye exams for preventive care")
            recommendations.append("• Keep using AANKH to maintain good screen habits")
        
        recommendations.append("\n⚠️ DISCLAIMER: This is NOT a medical diagnosis.")
        recommendations.append("Always consult a licensed optometrist for professional care.")
        
        # Display results
        self.results_text.config(state="normal")
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(1.0, "\n".join(recommendations))
        self.results_text.config(state="disabled")
    
    def close(self):
        """Close the eye test window."""
        if self.window:
            self.window.destroy()
            self.window = None


class PopupNotification:
    """Custom popup notification (Dynamic Island style)."""
    
    def __init__(self, parent_root):
        self.parent_root = parent_root
        self.popup = None
    
    def show(self, message, duration=3000, bg_color="#FF6B6B", fg_color="white"):
        """Show a popup notification that auto-disappears."""
        # Close existing popup if any
        if self.popup:
            try:
                self.popup.destroy()
            except:
                pass
        
        # Create popup window
        self.popup = tk.Toplevel(self.parent_root)
        self.popup.overrideredirect(True)  # Remove window decorations
        self.popup.attributes('-topmost', True)  # Always on top
        
        # Create notification frame with rounded appearance
        frame = tk.Frame(self.popup, bg=bg_color, padx=20, pady=15)
        frame.pack()
        
        # Message label
        label = tk.Label(
            frame,
            text=message,
            bg=bg_color,
            fg=fg_color,
            font=("Arial", 12, "bold")
        )
        label.pack()
        
        # Position at top-center of screen
        self.popup.update_idletasks()
        width = self.popup.winfo_width()
        height = self.popup.winfo_height()
        screen_width = self.popup.winfo_screenwidth()
        x = (screen_width - width) // 2
        y = 50  # 50 pixels from top
        self.popup.geometry(f"+{x}+{y}")
        
        # Auto-close after duration
        self.popup.after(duration, self._close_popup)
    
    def _close_popup(self):
        """Close the popup."""
        if self.popup:
            try:
                self.popup.destroy()
                self.popup = None
            except:
                pass


class AANKHApp:
    """GUI Dashboard for AANKH system."""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("AANKH - Health Monitor")
        self.root.geometry("900x850")
        
        self.monitor = HealthMonitor()
        self.running = False
        self.camera_label = None  # For embedded camera view
        
        # Custom popup notifications
        self.popup = PopupNotification(self.root)
        
        # Adaptive Learning System
        self.adaptive_learning = AdaptiveLearning()
        
        # Prescription Adjustment System
        self.prescription = PrescriptionAdjustment()
        
        # Eye Test Module
        self.eye_test = None
        
        # 20-20-20 Rule tracking
        self.last_break_time = time.time()
        self.break_interval = 20 * 60  # 20 minutes in seconds
        self.time_until_break = self.break_interval
        
        # Session tracking
        self.session_start_time = None
        self.total_screen_time = 0
        self.breaks_taken = 0
        self.session_distances = []  # Track distances for learning
        
        # Alert tracking
        self.last_distance_alert = 0
        self.last_blink_alert = 0
        self.alert_cooldown = 30  # seconds between same type of alert
        
        self._setup_ui()
        
    def _setup_ui(self):
        """Setup the user interface."""
        # Title
        title_label = tk.Label(
            self.root, 
            text="AANKH Health Monitor", 
            font=("Arial", 18, "bold")
        )
        title_label.pack(pady=10)
        
        # Camera View Frame (NEW - embedded camera)
        camera_frame = ttk.LabelFrame(self.root, text="Live Camera Feed", padding=10)
        camera_frame.pack(fill="both", expand=True, padx=20, pady=5)
        
        self.camera_label = tk.Label(camera_frame, text="Camera feed will appear here when monitoring starts", 
                                      bg="black", fg="white", font=("Arial", 12))
        self.camera_label.pack(fill="both", expand=True)
        
        # Metrics Frame
        metrics_frame = ttk.LabelFrame(self.root, text="Live Metrics", padding=20)
        metrics_frame.pack(fill="both", expand=False, padx=20, pady=10)
        
        # Distance (with gradient color indicator)
        self.distance_label = tk.Label(
            metrics_frame, 
            text="Distance: -- cm", 
            font=("Arial", 14, "bold"),
            padx=20,
            pady=10,
            relief="solid",
            borderwidth=2
        )
        self.distance_label.pack(pady=5)
        
        # Ambient Brightness
        self.ambient_label = tk.Label(
            metrics_frame, 
            text="Ambient Brightness: --", 
            font=("Arial", 14)
        )
        self.ambient_label.pack(pady=5)
        
        # NEW: Session Tracking Frame
        session_frame = ttk.LabelFrame(self.root, text="Session Info", padding=10)
        session_frame.pack(fill="x", padx=20, pady=5)
        
        session_grid = tk.Frame(session_frame)
        session_grid.pack()
        
        # Screen Time
        self.screen_time_label = tk.Label(
            session_grid,
            text="Screen Time: 0m",
            font=("Arial", 11)
        )
        self.screen_time_label.grid(row=0, column=0, padx=15, pady=2)
        
        # Breaks Taken
        self.breaks_label = tk.Label(
            session_grid,
            text="Breaks: 0",
            font=("Arial", 11)
        )
        self.breaks_label.grid(row=0, column=1, padx=15, pady=2)
        
        # Next Break Timer (20-20-20 Rule)
        self.break_timer_label = tk.Label(
            session_grid,
            text="Next Break: 20:00",
            font=("Arial", 11, "bold"),
            fg="blue"
        )
        self.break_timer_label.grid(row=0, column=2, padx=15, pady=2)
        
        # NEW: Adaptive Learning Insights
        learning_frame = ttk.LabelFrame(self.root, text="📊 Adaptive Learning Insights", padding=10)
        learning_frame.pack(fill="x", padx=20, pady=5)
        
        self.learning_label = tk.Label(
            learning_frame,
            text="Start a session to see personalized insights...",
            font=("Arial", 10),
            fg="gray",
            justify="left"
        )
        self.learning_label.pack(pady=5)
        
        # NEW: Prescription Adjustments Panel
        prescription_frame = ttk.LabelFrame(self.root, text="👓 Prescription Adjustments (Safe Mode)", padding=10)
        prescription_frame.pack(fill="x", padx=20, pady=5)
        
        prescription_controls = tk.Frame(prescription_frame)
        prescription_controls.pack(fill="x")
        
        self.prescription_toggle = tk.Button(
            prescription_controls,
            text="🔄 Enable Prescription Mode",
            command=self.toggle_prescription_mode,
            bg="#9C27B0",
            fg="white",
            font=("Arial", 11, "bold"),
            padx=15,
            pady=8
        )
        self.prescription_toggle.pack(side="left", padx=5)
        
        self.prescription_status_label = tk.Label(
            prescription_controls,
            text="Status: Prescription mode OFF | All changes revert on close",
            font=("Arial", 9),
            fg="gray",
            justify="left"
        )
        self.prescription_status_label.pack(side="left", padx=10, fill="x", expand=True)
        
        # Control Buttons
        control_frame = tk.Frame(self.root)
        control_frame.pack(pady=10)
        
        self.start_button = tk.Button(
            control_frame,
            text="▶ START MONITORING",
            command=self.start_monitoring,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 13, "bold"),
            padx=25,
            pady=12,
            relief="raised",
            borderwidth=3
        )
        self.start_button.pack(side="left", padx=5)
        
        self.stop_button = tk.Button(
            control_frame,
            text="⏹ STOP MONITORING",
            command=self.stop_monitoring,
            bg="#f44336",
            fg="white",
            font=("Arial", 13, "bold"),
            padx=25,
            pady=12,
            state="disabled",
            relief="raised",
            borderwidth=3
        )
        self.stop_button.pack(side="left", padx=5)
        
        # Eye Test Button
        self.eye_test_button = tk.Button(
            control_frame,
            text="👁️ EYE TEST",
            command=self.open_eye_test,
            bg="#2196F3",
            fg="white",
            font=("Arial", 12, "bold"),
            padx=20,
            pady=12,
            relief="raised",
            borderwidth=2
        )
        self.eye_test_button.pack(side="left", padx=5)
        
        # Status
        self.status_label = tk.Label(
            self.root,
            text="Status: Ready - Click 'START MONITORING' to begin",
            font=("Arial", 11, "bold"),
            fg="blue",
            bg="#E3F2FD",
            padx=10,
            pady=5,
            relief="solid",
            borderwidth=1
        )
        self.status_label.pack(pady=5, fill="x", padx=20)
    
    def start_monitoring(self):
        """Start the monitoring thread."""
        self.running = True
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        self.status_label.config(text="Status: Monitoring - Camera feed embedded below", fg="green")
        
        # Initialize timing
        self.last_log_time = time.time()
        self.session_start_time = time.time()
        self.last_break_time = time.time()
        self.breaks_taken = 0
        
        # Verify camera is working
        ret, test_frame = self.monitor.cap.read()
        if not ret:
            print("\n" + "="*70)
            print("ERROR: Cannot capture camera frames!")
            print("="*70)
            print("The camera might be in use by another application.")
            print("Please close other apps (Teams, Zoom, etc.) and try again.")
            print("="*70 + "\n")
            self.stop_monitoring()
            return
        
        # Start monitoring loop in main thread using after()
        self._monitor_frame()
        self._update_session_info()  # Start session info updates
    
    def stop_monitoring(self):
        """Stop the monitoring."""
        self.running = False
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
        self.status_label.config(text="Status: Stopped", fg="red")
        
        # Clear camera view
        self.camera_label.config(image='', text="Camera feed stopped")
        
        # Calculate final session time and record in adaptive learning
        if self.session_start_time:
            total_mins = (time.time() - self.session_start_time) / 60
            avg_distance = np.mean(self.session_distances) if self.session_distances else 0
            
            # Record session in adaptive learning
            self.adaptive_learning.record_session(total_mins, avg_distance, self.breaks_taken)
            
            print(f"\n[SESSION SUMMARY]")
            print(f"Total Screen Time: {int(total_mins)} minutes")
            print(f"Average Distance: {avg_distance:.1f} cm")
            print(f"Breaks Taken: {self.breaks_taken}")
            print(f"Recommended Breaks: {max(1, int(total_mins) // 20)}\n")
            
            # Reset session data
            self.session_distances = []
    
    def _monitor_frame(self):
        """Process a single frame (called repeatedly from main thread)."""
        if not self.running:
            return
        
        ret, frame = self.monitor.cap.read()
        if not ret:
            self.stop_monitoring()
            return
        
        # Flip frame horizontally (mirror effect)
        frame = cv2.flip(frame, 1)
        
        # Process frame
        metrics, annotated_frame = self.monitor.process_frame(frame)
        
        if metrics:
            # Update UI
            self._update_ui(metrics)
            
            # Check for alerts
            self._check_health_alerts(metrics)
            
            # Log metrics periodically
            if time.time() - self.last_log_time >= self.monitor.config['logging']['log_interval_seconds']:
                self.monitor.log_metrics(metrics)
                self.last_log_time = time.time()
        
        # Display webcam feed in embedded label (optimized)
        if self.monitor.config['display']['show_webcam_feed']:
            # Convert from BGR (OpenCV) to RGB (PIL)
            frame_rgb = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)
            
            # Convert to PIL Image
            pil_image = Image.fromarray(frame_rgb)
            
            # Apply prescription adjustments to camera feed
            if self.prescription.adjustments_active:
                pil_image = self.prescription.apply_to_image(pil_image)
            
            # Resize to fit in the label (using faster NEAREST for performance)
            display_width = 640
            display_height = 480
            pil_image = pil_image.resize((display_width, display_height), Image.Resampling.NEAREST)
            
            # Convert to ImageTk format
            photo = ImageTk.PhotoImage(image=pil_image)
            
            # Update the label
            self.camera_label.config(image=photo, text='')
            self.camera_label.image = photo  # Keep a reference!

        
        # Schedule next frame (faster for smoother feed)
        self.root.after(30, self._monitor_frame)  # ~33 FPS
    
    def _update_ui(self, metrics: Dict):
        """Update UI with new metrics."""
        distance = metrics['distance']
        
        # Record distance for adaptive learning
        self.adaptive_learning.record_distance(distance)
        if self.running:
            self.session_distances.append(distance)
        
        # Gradient color system based on distance
        # GREEN: 50-70cm (optimal)
        # YELLOW: 40-50cm or 70-90cm (acceptable)
        # RED: <40cm (too close) or >90cm (too far)
        
        if 50 <= distance <= 70:
            # Optimal range - GREEN gradient
            bg_color = "#4CAF50"  # Green
            text_color = "white"
            status_text = "✓ OPTIMAL"
        elif 45 <= distance < 50:
            # Slightly too close - YELLOW-GREEN
            bg_color = "#8BC34A"  # Light green
            text_color = "black"
            status_text = "↔ ACCEPTABLE"
        elif 70 < distance <= 75:
            # Slightly too far - YELLOW-GREEN
            bg_color = "#CDDC39"  # Lime
            text_color = "black"
            status_text = "↔ ACCEPTABLE"
        elif 40 <= distance < 45:
            # Getting too close - YELLOW
            bg_color = "#FFC107"  # Amber/Yellow
            text_color = "black"
            status_text = "⚠ GETTING CLOSE"
        elif 75 < distance <= 85:
            # Getting too far - YELLOW
            bg_color = "#FFC107"  # Amber/Yellow
            text_color = "black"
            status_text = "⚠ GETTING FAR"
        elif distance < 40:
            # Too close - RED
            bg_color = "#F44336"  # Red
            text_color = "white"
            status_text = "✗ TOO CLOSE"
        else:  # distance > 85
            # Too far - ORANGE-RED
            bg_color = "#FF5722"  # Deep Orange
            text_color = "white"
            status_text = "✗ TOO FAR"
        
        self.distance_label.config(
            text=f"Distance: {distance:.1f} cm | {status_text}",
            bg=bg_color,
            fg=text_color
        )
        self.ambient_label.config(text=f"Ambient Brightness: {metrics['ambient']:.1f}")
        
        # Update adaptive learning insights
        self._update_learning_insights()
    
    def _update_session_info(self):
        """Update session tracking info (called every second)."""
        if not self.running:
            return
        
        # Update screen time
        if self.session_start_time:
            total_seconds = int(time.time() - self.session_start_time)
            mins = total_seconds // 60
            secs = total_seconds % 60
            self.screen_time_label.config(text=f"Screen Time: {mins}m {secs}s")
        
        # Update breaks taken
        self.breaks_label.config(text=f"Breaks: {self.breaks_taken}")
        
        # Update 20-20-20 timer
        time_since_break = time.time() - self.last_break_time
        time_remaining = max(0, self.break_interval - time_since_break)
        mins = int(time_remaining // 60)
        secs = int(time_remaining % 60)
        self.break_timer_label.config(text=f"Next Break: {mins:02d}:{secs:02d}")
        
        # Check if break time
        if time_remaining <= 0:
            self._trigger_break_reminder()
        
        # Change color when break is near (< 2 minutes)
        if time_remaining < 120:
            self.break_timer_label.config(fg="red")
        else:
            self.break_timer_label.config(fg="blue")
        
        # Schedule next update
        self.root.after(1000, self._update_session_info)
    
    def _trigger_break_reminder(self):
        """Show 20-20-20 rule break reminder."""
        self.last_break_time = time.time()
        self.breaks_taken += 1
        
        # Record alert compliance in adaptive learning
        self.adaptive_learning.record_alert_response(complied=True)
        
        # Show custom popup notification
        self.popup.show(
            "⏰ BREAK TIME! Look 20 feet away for 20 seconds",
            duration=3000,
            bg_color="#4CAF50",
            fg_color="white"
        )
        
        # Update status bar
        self.status_label.config(
            text="⚠️ BREAK TIME! Look 20 feet away for 20 seconds",
            fg="red"
        )
        
        # Reset status after 20 seconds
        self.root.after(20000, lambda: self.status_label.config(
            text="Status: Monitoring - Camera feed embedded below",
            fg="green"
        ))
    
    def _check_health_alerts(self, metrics: Dict):
        """Check metrics and show health alerts."""
        current_time = time.time()
        
        # Distance alert (too close)
        if metrics['distance'] < 30:
            if current_time - self.last_distance_alert > self.alert_cooldown:
                self.last_distance_alert = current_time
                self.popup.show(
                    f"⚠️ Too Close! {metrics['distance']:.0f}cm - Move back to 50-70cm",
                    duration=3000,
                    bg_color="#FF6B6B",
                    fg_color="white"
                )
        
        # Distance alert (too far)
        elif metrics['distance'] > 100:
            if current_time - self.last_distance_alert > self.alert_cooldown:
                self.last_distance_alert = current_time
                self.popup.show(
                    f"📏 Too Far! {metrics['distance']:.0f}cm - Move closer",
                    duration=3000,
                    bg_color="#FFA500",
                    fg_color="white"
                )
    
    def _update_learning_insights(self):
        """Update adaptive learning insights display."""
        insights = self.adaptive_learning.get_insights()
        
        text_parts = []
        
        if insights['total_sessions'] > 0:
            text_parts.append(f"Sessions: {insights['total_sessions']} | ")
            text_parts.append(f"Total Hours: {insights['total_hours']:.1f}h | ")
            text_parts.append(f"Compliance: {insights['compliance_score']}%")
            
            if insights['avg_distance']:
                text_parts.append(f" | Your Avg Distance: {insights['avg_distance']:.1f}cm")
            
            if insights['optimal_distance']:
                text_parts.append(f" | Learned Optimal: {insights['optimal_distance']:.1f}cm")
        else:
            text_parts.append("Start monitoring to see personalized insights...")
        
        self.learning_label.config(text="".join(text_parts))
    
    def toggle_prescription_mode(self):
        """Toggle prescription-based adjustments on/off."""
        if self.prescription.adjustments_active:
            # Disable
            self.prescription.disable_adjustments()
            self.prescription_toggle.config(
                text="🔄 Enable Prescription Mode",
                bg="#9C27B0"
            )
            self.prescription_status_label.config(
                text="Status: Prescription mode OFF | All changes revert on close",
                fg="gray"
            )
            self.popup.show(
                "Prescription adjustments DISABLED",
                duration=2000,
                bg_color="#FF9800",
                fg_color="white"
            )
        else:
            # Enable
            if self.prescription.enable_adjustments():
                self.prescription_toggle.config(
                    text="⏸ Disable Prescription Mode",
                    bg="#FF5722"
                )
                summary = self.prescription.get_adjustment_summary()
                self.prescription_status_label.config(
                    text=f"Status: ACTIVE | {summary.split(chr(10))[1:][0] if len(summary.split(chr(10))) > 1 else 'Adjustments applied'}",
                    fg="green"
                )
                self.popup.show(
                    "✅ Prescription adjustments ENABLED\n(Safe - reverts on close)",
                    duration=3000,
                    bg_color="#4CAF50",
                    fg_color="white"
                )
            else:
                self.popup.show(
                    "❌ No prescription data found!\nComplete Eye Test first.",
                    duration=3000,
                    bg_color="#F44336",
                    fg_color="white"
                )
    
    def open_eye_test(self):
        """Open the eye test module."""
        if not self.eye_test:
            self.eye_test = EyeTestModule(self.root)
        self.eye_test.open()
    
    def run(self):
        """Run the application."""
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()
    
    def on_closing(self):
        """Handle window closing - CRITICAL: Restore all settings."""
        print("\n🛑 Closing AANKH application...")
        
        # Stop monitoring
        self.running = False
        time.sleep(0.5)  # Give time for threads to finish
        
        # CRITICAL: Restore all prescription adjustments
        self.prescription.restore_original_settings()
        
        # Cleanup
        self.monitor.cleanup()
        
        print("✅ Application closed safely - all settings restored\n")
        self.root.destroy()


def main():
    """Main entry point."""
    print("=" * 60)
    print("AANKH - Adjustment Algorithm for Nurturing Keen Sights and Health")
    print("=" * 60)
    print()
    
    # Check if config exists
    if not os.path.exists("config.json"):
        print("WARNING: config.json not found. Using default settings.")
        print("         You can create config.json to customize settings.")
        print()
    
    try:
        app = AANKHApp()
        app.run()
    except KeyboardInterrupt:
        print("\nShutting down AANKH...")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

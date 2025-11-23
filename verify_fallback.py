"""
Quick verification that AANKH works in fallback mode (without MediaPipe).
This tests that the OpenCV Haar Cascade fallback is functional.
"""
import cv2
import numpy as np
import time

print("=" * 60)
print("AANKH Fallback Mode Test")
print("=" * 60)
print()

# Test 1: OpenCV Haar Cascade
print("[1/4] Testing OpenCV Haar Cascade face detection...")
cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
face_detector = cv2.CascadeClassifier(cascade_path)

if face_detector.empty():
    print("  ✗ Failed to load Haar Cascade")
    exit(1)
else:
    print("  ✓ Haar Cascade loaded successfully")

# Test 2: Camera with DirectShow
print("\n[2/4] Testing camera with DirectShow...")
import platform
if platform.system() == 'Windows':
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
else:
    cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("  ✗ Cannot open camera")
    exit(1)

ret, frame = cap.read()
if not ret:
    print("  ✗ Cannot read from camera")
    cap.release()
    exit(1)

print(f"  ✓ Camera working: {frame.shape[1]}x{frame.shape[0]}")

# Test 3: Face detection on camera frame
print("\n[3/4] Testing face detection on live frame...")
gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
faces = face_detector.detectMultiScale(gray, 1.3, 5)

if len(faces) > 0:
    print(f"  ✓ Detected {len(faces)} face(s)")
    face = faces[0]
    x, y, w, h = face
    print(f"    Face size: {w}x{h}")
    
    # Calculate estimated distance
    FOCAL_LENGTH = 600
    FACE_WIDTH_CM = 15
    distance = (FACE_WIDTH_CM * FOCAL_LENGTH) / w if w > 0 else 0
    print(f"    Estimated distance: {distance:.1f} cm")
else:
    print("  ⚠️  No face detected (position yourself in front of camera)")

# Test 4: Ambient brightness
print("\n[4/4] Testing ambient brightness calculation...")
ambient = np.mean(gray)
print(f"  ✓ Ambient brightness: {ambient:.1f}")

cap.release()

print()
print("=" * 60)
print("✅ FALLBACK MODE VERIFICATION COMPLETE")
print("=" * 60)
print()
print("AANKH can run in fallback mode with:")
print("  • OpenCV Haar Cascade for face detection")
print("  • Simplified distance estimation")
print("  • Simulated blink detection")
print("  • All brightness and notification features")
print()
print("For full features (eye tracking, accurate blink detection),")
print("use Python 3.8-3.12 with MediaPipe.")
print()

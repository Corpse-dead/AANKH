"""Quick camera test with DirectShow backend"""
import cv2

print("Testing camera with DirectShow backend...")
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
print(f"Camera opened: {cap.isOpened()}")

if cap.isOpened():
    ret, frame = cap.read()
    print(f"Frame captured: {ret}")
    if ret:
        print(f"Frame shape: {frame.shape}")
        print("✓ Camera is working!")
    else:
        print("✗ Camera opened but cannot read frames")
else:
    print("✗ Cannot open camera")

cap.release()

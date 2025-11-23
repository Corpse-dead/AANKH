"""Check camera permissions and access on Windows."""
import cv2
import sys

print("=" * 70)
print("CAMERA DIAGNOSTIC TOOL")
print("=" * 70)

# Test 1: Check if camera can be opened
print("\n1. Testing camera access...")
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not cap.isOpened():
    print("   [FAIL] Cannot open camera!")
    print("\n   Possible reasons:")
    print("   - Another application is using the camera (Teams, Zoom, Skype, etc.)")
    print("   - Camera permissions denied in Windows Settings")
    print("   - Camera disabled in Device Manager")
    print("   - Camera driver issue")
    print("\n   HOW TO FIX:")
    print("   1. Close all apps that might use the camera")
    print("   2. Go to Windows Settings > Privacy > Camera")
    print("   3. Enable 'Allow apps to access your camera'")
    print("   4. Enable 'Allow desktop apps to access your camera'")
    sys.exit(1)
else:
    print("   [PASS] Camera opened successfully")

# Test 2: Check camera properties
print("\n2. Checking camera properties...")
width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
fps = cap.get(cv2.CAP_PROP_FPS)
print(f"   Resolution: {int(width)}x{int(height)}")
print(f"   FPS: {fps}")

# Test 3: Try to read a frame
print("\n3. Testing frame capture...")
ret, frame = cap.read()

if not ret:
    print("   [FAIL] Cannot read frames from camera!")
    print("   The camera opened but cannot capture frames.")
    print("   This might be a driver or hardware issue.")
    cap.release()
    sys.exit(1)
else:
    print(f"   [PASS] Frame captured successfully (shape: {frame.shape})")

# Test 4: Check if we can display the frame
print("\n4. Testing window display...")
print("   Creating window...")

try:
    cv2.namedWindow('Camera Check', cv2.WINDOW_NORMAL)
    cv2.resizeWindow('Camera Check', 640, 480)
    cv2.moveWindow('Camera Check', 200, 200)
    
    # Add text to frame
    cv2.putText(frame, 'Camera is working!', (50, 50), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    cv2.putText(frame, 'Press any key to close', (50, 100), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1)
    
    cv2.imshow('Camera Check', frame)
    print("   [INFO] A window should appear now with your camera feed!")
    print("   If you don't see it, check if it's behind other windows.")
    print("\n   Press ANY KEY in the camera window to close...")
    
    cv2.waitKey(0)
    print("   [PASS] Window displayed successfully")
    
except Exception as e:
    print(f"   [FAIL] Error displaying window: {e}")
finally:
    cap.release()
    cv2.destroyAllWindows()

print("\n" + "=" * 70)
print("DIAGNOSTIC COMPLETE")
print("=" * 70)
print("\nIf all tests passed, your camera is working correctly.")
print("If the AANKH app still doesn't show the camera:")
print("  1. Make sure no other app is using the camera")
print("  2. Try restarting the AANKH application")
print("  3. Check Windows camera privacy settings")

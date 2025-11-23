"""Test camera access and window creation."""
import cv2
import time

print("Testing camera access...")

# Test 1: Can we open the camera?
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
print(f"Camera opened: {cap.isOpened()}")

if not cap.isOpened():
    print("ERROR: Cannot open camera!")
    print("Possible issues:")
    print("  - Camera is being used by another application")
    print("  - Camera permissions not granted")
    print("  - Camera driver issue")
    exit(1)

# Test 2: Can we read frames?
ret, frame = cap.read()
print(f"Frame read successful: {ret}")
if ret:
    print(f"Frame shape: {frame.shape}")
else:
    print("ERROR: Cannot read frames from camera!")
    cap.release()
    exit(1)

# Test 3: Can we create and display a window?
print("\nCreating display window...")
window_name = 'Camera Test'
cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
cv2.resizeWindow(window_name, 640, 480)
cv2.moveWindow(window_name, 100, 100)

print("Window created. Displaying camera feed for 5 seconds...")
print("You should see a window titled 'Camera Test' with your camera feed.")

start_time = time.time()
frame_count = 0

while time.time() - start_time < 5:
    ret, frame = cap.read()
    if ret:
        # Add text to frame
        cv2.putText(frame, 'Camera is working! Press Q to quit', 
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 
                   0.7, (0, 255, 0), 2)
        
        cv2.imshow(window_name, frame)
        frame_count += 1
        
        # Check for 'q' key
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    else:
        print(f"Failed to read frame at {time.time() - start_time:.1f}s")

print(f"\nTest complete! Displayed {frame_count} frames.")

cap.release()
cv2.destroyAllWindows()

print("\nCamera access test PASSED!")
print("The camera is working correctly.")

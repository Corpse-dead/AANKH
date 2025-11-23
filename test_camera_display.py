"""
Simple camera viewer to test if camera feed displays correctly.
Press 'q' to quit.
"""
import cv2
import platform

print("Starting camera test...")
print("Press 'q' to quit")
print()

# Open camera with DirectShow on Windows
if platform.system() == 'Windows':
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
else:
    cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("ERROR: Cannot open camera!")
    exit(1)

print("Camera opened successfully!")
print("Displaying feed...")

while True:
    ret, frame = cap.read()
    
    if not ret:
        print("ERROR: Cannot read frame!")
        break
    
    # Add text to frame
    cv2.putText(frame, "Camera Test - Press 'q' to quit", 
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    
    # Display the frame
    cv2.imshow('AANKH Camera Test', frame)
    
    # Check for 'q' key
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
print("\nCamera test complete!")

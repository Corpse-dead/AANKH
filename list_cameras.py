"""
Detect all available cameras on your system.
Useful for finding virtual cameras after installing OBS/ManyCam.
"""

import cv2
import sys

print("=" * 70)
print("CAMERA DETECTION TOOL")
print("=" * 70)
print("\nScanning for available cameras...\n")

found_cameras = []

# Test camera indices 0-9
for i in range(10):
    cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
    
    if cap.isOpened():
        # Try to read a frame to confirm it's working
        ret, frame = cap.read()
        
        if ret:
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            print(f"✅ Camera {i} - WORKING")
            print(f"   Resolution: {width}x{height}")
            
            # Try to get camera backend info
            backend = cap.getBackendName()
            print(f"   Backend: {backend}")
            
            found_cameras.append(i)
        else:
            print(f"⚠️  Camera {i} - Opens but cannot read frames")
        
        cap.release()

print("\n" + "=" * 70)
print("SUMMARY")
print("=" * 70)

if found_cameras:
    print(f"\nFound {len(found_cameras)} working camera(s):")
    for idx in found_cameras:
        if idx == 0:
            print(f"  • Camera {idx} - Usually your physical webcam")
        elif idx == 1:
            print(f"  • Camera {idx} - Likely a virtual camera (OBS/ManyCam)")
        else:
            print(f"  • Camera {idx} - Additional camera or virtual device")
    
    print("\n" + "-" * 70)
    print("TO USE A SPECIFIC CAMERA IN AANKH:")
    print("-" * 70)
    print("\n1. Open config.json")
    print('2. Change "device_id": 0 to "device_id": X')
    print("   (where X is the camera number you want to use)")
    print("3. Save and restart AANKH")
    print("\nExample:")
    print('  "camera": {')
    print('    "device_id": 1,  // Use virtual camera')
    print('    "fps": 30,')
    print('    "resolution": [640, 480]')
    print('  }')
    
else:
    print("\n❌ No working cameras found!")
    print("\nPossible reasons:")
    print("  • No camera connected")
    print("  • Camera drivers not installed")
    print("  • All cameras in use by other applications")
    print("  • Camera disabled in Device Manager")
    print("\nTroubleshooting:")
    print("  1. Close all apps using the camera (Teams, Zoom, Meet, etc.)")
    print("  2. Check Device Manager (Win+X → Device Manager)")
    print("  3. Look under 'Cameras' or 'Imaging devices'")
    print("  4. Make sure camera is enabled")

print("\n" + "=" * 70)

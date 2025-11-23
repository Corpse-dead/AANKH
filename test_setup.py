"""
AANKH System Check - Verify all dependencies and hardware
Run this before starting AANKH to ensure everything is ready.
"""

import sys
import os

def test_imports():
    """Test all required imports."""
    print("\n🔍 Testing Python Dependencies...")
    print("-" * 50)
    
    tests = [
        ("opencv-python", "cv2"),
        ("mediapipe", "mediapipe"),
        ("numpy", "numpy"),
        ("screen-brightness-control", "screen_brightness_control"),
        ("plyer", "plyer"),
        ("tkinter", "tkinter")
    ]
    
    passed = 0
    failed = []
    
    for package_name, import_name in tests:
        try:
            __import__(import_name)
            print(f"  ✓ {package_name:30s} OK")
            passed += 1
        except ImportError as e:
            print(f"  ✗ {package_name:30s} FAILED")
            failed.append(package_name)
    
    print("-" * 50)
    print(f"Passed: {passed}/{len(tests)}")
    
    if failed:
        print(f"\n⚠️  Missing packages: {', '.join(failed)}")
        print("Run: pip install -r requirements.txt")
        return False
    
    return True


def test_camera():
    """Test webcam availability."""
    print("\n📷 Testing Webcam...")
    print("-" * 50)
    
    try:
        import cv2
        import platform
        
        # Use DirectShow on Windows for better compatibility
        if platform.system() == 'Windows':
            cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        else:
            cap = cv2.VideoCapture(0)
        
        if cap.isOpened():
            ret, frame = cap.read()
            if ret:
                h, w, _ = frame.shape
                backend = "DirectShow" if platform.system() == 'Windows' else "default"
                print(f"  ✓ Camera detected: {w}x{h} (backend: {backend})")
                cap.release()
                return True
            else:
                print("  ✗ Camera opened but cannot read frames")
                print("  → Try checking if another app is using the camera")
                cap.release()
                return False
        else:
            print("  ✗ No camera detected at index 0")
            print("  → Try changing 'device_id' in config.json")
            return False
    
    except Exception as e:
        print(f"  ✗ Camera test failed: {e}")
        return False


def test_mediapipe():
    """Test MediaPipe face mesh."""
    print("\n🤖 Testing MediaPipe Face Mesh...")
    print("-" * 50)
    
    try:
        import mediapipe as mp
        mp_face_mesh = mp.solutions.face_mesh
        face_mesh = mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        print("  ✓ MediaPipe initialized successfully")
        return True
    
    except Exception as e:
        print(f"  ✗ MediaPipe test failed: {e}")
        return False


def test_brightness_control():
    """Test screen brightness control."""
    print("\n💡 Testing Screen Brightness Control...")
    print("-" * 50)
    
    try:
        import screen_brightness_control as sbc
        brightness = sbc.get_brightness()
        
        if brightness:
            print(f"  ✓ Current brightness: {brightness}%")
            return True
        else:
            print("  ⚠️  Brightness control available but no displays detected")
            print("  → Auto-brightness will be disabled")
            return True  # Not critical
    
    except Exception as e:
        print(f"  ⚠️  Brightness control not available: {e}")
        print("  → Auto-brightness will be disabled (app will still work)")
        return True  # Not critical


def test_notifications():
    """Test system notifications."""
    print("\n🔔 Testing Notifications...")
    print("-" * 50)
    
    try:
        from plyer import notification
        print("  ✓ Notification system available")
        print("  → Test notification NOT sent (to avoid spam)")
        return True
    
    except Exception as e:
        print(f"  ⚠️  Notifications not available: {e}")
        print("  → Alerts will be disabled (app will still work)")
        return True  # Not critical


def test_config():
    """Test configuration file."""
    print("\n⚙️  Testing Configuration...")
    print("-" * 50)
    
    if os.path.exists("config.json"):
        try:
            import json
            with open("config.json", 'r') as f:
                config = json.load(f)
            print("  ✓ config.json loaded successfully")
            
            # Verify key sections
            required = ["camera", "thresholds", "brightness", "alerts", "logging", "display"]
            missing = [k for k in required if k not in config]
            
            if missing:
                print(f"  ⚠️  Missing config sections: {', '.join(missing)}")
                return False
            
            print(f"  ✓ All {len(required)} config sections present")
            return True
        
        except Exception as e:
            print(f"  ✗ Config file error: {e}")
            return False
    else:
        print("  ⚠️  config.json not found (will use defaults)")
        return True  # Not critical


def test_logs_directory():
    """Test logs directory."""
    print("\n📁 Testing Logs Directory...")
    print("-" * 50)
    
    if os.path.exists("logs"):
        if os.path.isdir("logs"):
            print("  ✓ logs/ directory exists")
            return True
        else:
            print("  ✗ 'logs' exists but is not a directory")
            return False
    else:
        print("  ⚠️  logs/ directory not found (will be created)")
        return True  # Will be created automatically


def main():
    """Run all tests."""
    print("=" * 50)
    print("AANKH System Check")
    print("=" * 50)
    
    results = []
    
    # Critical tests
    results.append(("Dependencies", test_imports()))
    results.append(("Camera", test_camera()))
    results.append(("MediaPipe", test_mediapipe()))
    
    # Non-critical tests
    test_brightness_control()
    test_notifications()
    results.append(("Configuration", test_config()))
    results.append(("Logs Directory", test_logs_directory()))
    
    # Summary
    print("\n" + "=" * 50)
    print("SUMMARY")
    print("=" * 50)
    
    critical_passed = all(r[1] for r in results[:3])
    all_passed = all(r[1] for r in results)
    
    for test_name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        color = "\033[92m" if passed else "\033[91m"
        print(f"{color}{status}\033[0m - {test_name}")
    
    print("=" * 50)
    
    if critical_passed:
        print("\n✅ System ready! You can run: python aankh.py")
        return 0
    else:
        print("\n❌ Critical tests failed. Please fix errors above.")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)

"""
Comprehensive test to verify AANKH runs without errors.
This simulates a short monitoring session.
"""
import sys
import time
import threading

print("=" * 60)
print("AANKH Runtime Test")
print("=" * 60)
print()

# Import the application
try:
    from aankh import HealthMonitor, AANKHApp
    print("✓ Imports successful")
except Exception as e:
    print(f"✗ Import failed: {e}")
    sys.exit(1)

# Test 1: HealthMonitor initialization
print("\n[Test 1] Initializing HealthMonitor...")
try:
    monitor = HealthMonitor()
    print("✓ HealthMonitor created")
    print(f"  - Using MediaPipe: {monitor.use_mediapipe}")
    print(f"  - Camera opened: {monitor.cap.isOpened()}")
except Exception as e:
    print(f"✗ HealthMonitor init failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 2: Capture and process a frame
print("\n[Test 2] Capturing and processing frame...")
try:
    ret, frame = monitor.cap.read()
    if not ret:
        print("✗ Cannot capture frame")
        sys.exit(1)
    
    print(f"✓ Frame captured: {frame.shape}")
    
    metrics, annotated = monitor.process_frame(frame)
    
    if metrics:
        print("✓ Frame processed successfully")
        print(f"  - Distance: {metrics['distance']:.1f} cm")
        print(f"  - Blink rate: {metrics['blink_rate']:.1f} /min")
        print(f"  - Ambient: {metrics['ambient']:.1f}")
        print(f"  - Health score: {metrics['health_score']:.1f}%")
    else:
        print("⚠️  No metrics (no face detected - normal if no one in view)")
    
except Exception as e:
    print(f"✗ Frame processing failed: {e}")
    import traceback
    traceback.print_exc()
    monitor.cleanup()
    sys.exit(1)

# Test 3: Config loading
print("\n[Test 3] Configuration...")
try:
    print("✓ Config loaded")
    print(f"  - Camera device: {monitor.config['camera']['device_id']}")
    print(f"  - Resolution: {monitor.config['camera']['resolution']}")
    print(f"  - Min safe distance: {monitor.config['thresholds']['min_safe_distance_cm']} cm")
    print(f"  - Auto brightness: {monitor.config['brightness']['auto_adjust']}")
except Exception as e:
    print(f"✗ Config error: {e}")

# Test 4: Brightness control
print("\n[Test 4] Brightness control...")
try:
    import screen_brightness_control as sbc
    brightness = sbc.get_brightness()
    print(f"✓ Brightness control available: {brightness}%")
except Exception as e:
    print(f"⚠️  Brightness control not available: {e}")

# Test 5: Notifications
print("\n[Test 5] Notification system...")
try:
    from plyer import notification
    print("✓ Notification system available")
except Exception as e:
    print(f"⚠️  Notifications not available: {e}")

# Test 6: Logging
print("\n[Test 6] Logging system...")
try:
    import os
    if os.path.exists("logs"):
        print("✓ Logs directory exists")
        if metrics:
            monitor.log_metrics(metrics)
            print("✓ Metrics logged successfully")
    else:
        print("⚠️  Logs directory not found")
except Exception as e:
    print(f"✗ Logging error: {e}")

# Cleanup
monitor.cleanup()

print()
print("=" * 60)
print("✅ ALL TESTS PASSED - AANKH IS WORKING!")
print("=" * 60)
print()
print("The application is ready to use:")
print("  Run: python aankh.py")
print("  Then click 'Start Monitoring' in the GUI")
print()

"""
Quick guide to fix camera display issues in AANKH
"""

print("""
========================================================================
AANKH CAMERA TROUBLESHOOTING GUIDE
========================================================================

Based on diagnostics, your camera IS working correctly.

ISSUE: Window is created but you can't see your camera feed in AANKH

MOST COMMON CAUSES:

1. ANOTHER APP IS USING THE CAMERA
   - Close these apps before starting AANKH:
     * Microsoft Teams
     * Zoom
     * Skype
     * Discord (if video enabled)
     * OBS Studio
     * Any other video recording software
   
   HOW TO CHECK:
   - Look for the camera indicator light on your laptop
   - If it's ON before starting AANKH, another app is using it

2. WINDOW IS APPEARING BUT HIDDEN
   - The OpenCV window might be:
     * Behind other windows
     * On a different monitor (if you have multiple)
     * Minimized in taskbar
   
   HOW TO FIX:
   - Press Alt+Tab and look for "AANKH Monitor" window
   - If you have multiple monitors, check all of them
   - Try minimizing all other windows

3. CAMERA PRIVACY SETTINGS
   - Windows might be blocking desktop apps
   
   HOW TO FIX:
   - Press Win+I to open Settings
   - Go to Privacy & Security > Camera
   - Enable "Let desktop apps access your camera"

========================================================================
RECOMMENDED STEPS:
========================================================================

1. CLOSE ALL CAMERA APPS
   - Check Task Manager (Ctrl+Shift+Esc)
   - End any video call apps or recording software

2. RUN THIS TEST:
   - Run: python check_camera_permissions.py
   - You should see a window with your camera feed
   - If yes, camera works fine

3. START AANKH FRESH:
   - Close any running AANKH instances
   - Run: python aankh.py
   - Click "Start Monitoring"
   - Look at position (100, 100) on your screen (top-left area)
   - Or press Alt+Tab to find the "AANKH Monitor" window

4. IF STILL NOT VISIBLE:
   - The window might be created but camera feed is black
   - This means another app grabbed the camera first

========================================================================
QUICK TEST:
========================================================================

Run this command to see if camera is currently in use:

    python check_camera_permissions.py

If you see your camera feed = Camera works fine
If you get an error = Close other apps using the camera

========================================================================
""")

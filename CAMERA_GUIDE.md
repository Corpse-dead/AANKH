# How to Use AANKH - Camera Display Guide

## Quick Start

### Step 1: Launch AANKH
```powershell
.\.venv\Scripts\Activate.ps1
python aankh.py
```

### Step 2: You'll See TWO Windows

1. **GUI Dashboard Window** (appears immediately)
   - Shows health metrics
   - Has "Start Monitoring" and "Stop Monitoring" buttons
   - Status messages

2. **Camera Feed Window** (appears AFTER you click "Start Monitoring")
   - Shows live webcam feed
   - Displays face detection
   - Shows real-time metrics overlay

---

## Important: Camera Feed Only Appears When Monitoring

**The camera window will NOT appear until you:**
1. See the GUI dashboard window
2. Click the green "Start Monitoring" button
3. Wait 1-2 seconds

**Then you'll see:**
- A second window titled "AANKH Monitor"
- Your webcam feed
- Face detection rectangle (if face detected)
- Metrics overlay showing distance, blinks, health score

---

## Troubleshooting

### "I don't see any camera feed!"

**Solution 1**: Make sure you clicked "Start Monitoring"
- The camera feed only appears AFTER you start monitoring
- Look for the green "Start Monitoring" button in the GUI

**Solution 2**: Check if the camera window is behind other windows
- The OpenCV window might open behind your browser or other apps
- Press `Alt+Tab` to cycle through windows
- Look for "AANKH Monitor" window

**Solution 3**: Test camera separately
```powershell
python test_camera_display.py
```
This will show ONLY the camera feed (no GUI)
Press 'q' to close it

**Solution 4**: Make sure webcam feed is enabled in config
Check `config.json`:
```json
"display": {
    "show_webcam_feed": true  ← Should be true
}
```

---

## What You Should See

### 1. GUI Dashboard (appears immediately)
```
┌─────────────────────────────────────┐
│     AANKH Health Monitor            │
├─────────────────────────────────────┤
│  Live Metrics                       │
│  Distance: -- cm                    │
│  Blink Rate: -- /min                │
│  Ambient Brightness: --             │
│  Health Score: --%                  │
│  [Progress Bar]                     │
│                                     │
│  [Start Monitoring] [Stop Monitor] │
│                                     │
│  Status: Ready - Click Start...    │
└─────────────────────────────────────┘
```

### 2. Camera Window (appears after clicking Start)
```
┌─────────────────────────────────────┐
│  AANKH Monitor                      │
├─────────────────────────────────────┤
│  [Live camera feed with your face]  │
│  [Green rectangle around face]      │
│                                     │
│  Distance: 45.5cm                   │
│  Blinks/min: 8                      │
│  Health: 85%                        │
│  FALLBACK MODE                      │
└─────────────────────────────────────┘
```

---

## Controls

### In GUI Dashboard:
- **Start Monitoring**: Begins health monitoring and opens camera
- **Stop Monitoring**: Stops monitoring and closes camera
- **Close Window (X)**: Exits application completely

### In Camera Window:
- **Press 'q'**: Stop monitoring and close camera
- **Click X**: Close camera but keep GUI running

---

## Full Usage Flow

1. **Run**: `python aankh.py`
2. **Wait**: GUI dashboard appears (1-2 seconds)
3. **Click**: Green "Start Monitoring" button
4. **See**: Camera window appears showing your face
5. **Monitor**: Watch metrics update in real-time
6. **Stop**: Click "Stop Monitoring" or press 'q' in camera window
7. **Close**: Close GUI window to exit

---

## Testing Camera Separately

If you want to verify your camera works:

```powershell
# Simple camera test (no GUI, just webcam)
python test_camera_display.py
```

This will:
- Open ONLY a camera window
- Show your webcam feed immediately
- Press 'q' to close

---

## Common Issues

### Camera window doesn't appear
- Did you click "Start Monitoring"? (Most common issue!)
- Check if window is minimized or behind other windows
- Try `Alt+Tab` to find it

### Camera shows but no face detection
- Make sure you're in front of the camera
- Check lighting (room should be reasonably lit)
- Position yourself 30-100 cm from screen

### Everything is black
- Camera might be in use by another app
- Close Zoom, Teams, Skype, etc.
- Restart the application

---

## Summary

**Camera feed is NORMAL to not appear immediately!**

The workflow is:
1. Launch app → GUI appears
2. Click "Start Monitoring" → Camera window appears
3. Monitor your health
4. Click "Stop" or press 'q' → Camera closes
5. Close GUI → App exits

**This is by design** - the camera only activates when you're actively monitoring to save resources and privacy.

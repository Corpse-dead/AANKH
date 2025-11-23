# Camera Sharing Guide - Use AANKH with Google Meet

## Problem
Windows cameras typically allow only ONE application to access them at a time.
- If Google Meet is using the camera, AANKH gets black frames
- If AANKH is using the camera, Google Meet can't access it

## Solution: Virtual Camera Software

### Option 1: OBS Studio Virtual Camera (FREE - Recommended)

**Download & Install:**
1. Download OBS Studio: https://obsproject.com/download
2. Install OBS Studio (it's free and open-source)
3. During installation, make sure "Virtual Camera" plugin is selected

**Setup:**
1. Open OBS Studio
2. In the Sources panel (bottom), click "+"
3. Select "Video Capture Device"
4. Name it "Webcam" and click OK
5. Select your physical webcam from the dropdown
6. Click "Start Virtual Camera" button (on the right side)

**Use in Applications:**
- **Google Meet**: Select "OBS Virtual Camera" as your camera
- **AANKH**: Keep using Camera 0 (your physical webcam)
- Now both apps can access camera feeds simultaneously!

**How it works:**
- OBS captures from your physical webcam
- OBS broadcasts a virtual camera that other apps can use
- Your physical webcam remains available for direct access

---

### Option 2: ManyCam (FREE version available)

**Download & Install:**
1. Download ManyCam: https://manycam.com/
2. Install the free version

**Setup:**
1. Open ManyCam
2. It automatically detects your webcam
3. The virtual camera starts automatically

**Use in Applications:**
- **Google Meet**: Select "ManyCam Virtual Webcam" 
- **AANKH**: Keep using Camera 0

---

### Option 3: Configure AANKH to Use Virtual Camera

If you prefer Google Meet to use the physical camera and AANKH to use virtual:

**Modify config.json:**
```json
{
  "camera": {
    "device_id": 1,  // Change from 0 to 1 (virtual camera)
    "fps": 30,
    "resolution": [640, 480]
  },
  ...
}
```

Then restart AANKH.

---

## Quick Test: Which Camera is Which?

Run this to list all available cameras:

```bash
python -c "import cv2; i=0; 
while i < 5: 
    cap = cv2.VideoCapture(i); 
    if cap.isOpened(): 
        print(f'Camera {i}: Available'); 
        cap.release(); 
    i+=1"
```

Output will show:
- Camera 0: Physical webcam (usually)
- Camera 1: Virtual camera (if installed)
- Camera 2+: Additional cameras

---

## Recommended Workflow

**For Daily Use with Google Meet:**

1. Install OBS Studio (one-time setup)
2. Start OBS Studio
3. Click "Start Virtual Camera" in OBS
4. In Google Meet: Select "OBS Virtual Camera"
5. In AANKH: Keep using default camera (Device 0)
6. Both work together! 🎉

**Benefits:**
- ✅ AANKH monitors your actual health metrics
- ✅ Google Meet shows you in calls
- ✅ Both run simultaneously
- ✅ OBS is free and lightweight

---

## Alternative: Sequential Use

If you don't want to install additional software:

1. **During Calls**: Use Google Meet only
2. **After Calls**: Close Meet, use AANKH for health monitoring
3. AANKH can log data and show you accumulated metrics

This way you use AANKH during focused work sessions between meetings.

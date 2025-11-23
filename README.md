# AANKH - Adjustment Algorithm for Nurturing Keen Sights and Health

A laptop-based health monitoring system that uses your webcam to track posture, eye strain, and ambient brightness, then automatically adjusts screen settings and provides health alerts.

## 🎯 Features

- **Real-time Face & Eye Tracking**: Uses MediaPipe Face Mesh for accurate facial landmark detection
- **Distance Monitoring**: Estimates head-to-screen distance and alerts when too close
- **Blink Detection**: Tracks blink rate to detect eye strain
- **Ambient Brightness Analysis**: Monitors lighting conditions via webcam
- **Automatic Brightness Adjustment**: Adjusts screen brightness based on conditions
- **Health Score Calculation**: Provides real-time health metrics (0-100%)
- **Smart Notifications**: System alerts for posture, eye strain, and break reminders
- **Session Logging**: Exports timestamped metrics to CSV for analysis
- **Interactive GUI Dashboard**: Live metrics display with tkinter interface

## 🖥️ System Requirements

- **Platform**: Windows or Linux laptop with webcam
- **Python**: 3.8 to 3.12 (⚠️ **Important**: MediaPipe doesn't support Python 3.13+ yet)
- **Webcam**: Built-in or USB camera (ensure it's not in use by other apps)
- **Optional**: Ambient light sensor support

### ⚠️ Python Version Compatibility

**CRITICAL**: MediaPipe currently supports Python 3.8 through 3.12 only. If you have Python 3.13, you need to:

1. **Option A (Recommended)**: Install Python 3.12 from [python.org](https://www.python.org/downloads/)
2. **Option B**: Use `py -3.12` if you have multiple Python versions installed
3. **Option C**: Wait for MediaPipe to release Python 3.13 support

Check your Python version:
```powershell
python --version
```

If you have Python 3.13, download Python 3.12 and use it specifically:
```powershell
# On Windows with multiple Python versions
py -3.12 -m venv venv
```

## 📦 Installation

### 1. Clone or Download

```bash
cd aankh
```

### 2. Create Virtual Environment (Recommended)

**Windows PowerShell:**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Linux/Mac:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

**Note**: On Linux, you may need additional packages:
```bash
# Ubuntu/Debian
sudo apt-get install python3-tk
sudo apt-get install libnotify-bin
```

## 🚀 Usage

### Quick Start

```bash
python aankh.py
```

### Using the GUI

1. Launch the application
2. Click **"Start Monitoring"** to begin health tracking
3. The webcam feed will show your face with landmarks
4. Live metrics update in real-time:
   - Distance from screen
   - Blink rate (blinks per minute)
   - Ambient brightness
   - Overall health score

### Keyboard Shortcuts

- Press `q` in the webcam window to quit
- Close the GUI window to stop monitoring

## ⚙️ Configuration

Edit `config.json` to customize behavior:

```json
{
  "camera": {
    "device_id": 0,          // Camera index (0 = default)
    "fps": 30,
    "resolution": [640, 480]
  },
  "thresholds": {
    "min_safe_distance_cm": 30,        // Alert if closer than this
    "max_safe_distance_cm": 100,       // Alert if farther than this
    "min_blinks_per_minute": 5,        // Alert if fewer blinks
    "eye_aspect_ratio_threshold": 0.25 // Blink detection sensitivity
  },
  "brightness": {
    "auto_adjust": true,     // Enable auto brightness
    "min_brightness": 20,    // Minimum screen brightness %
    "max_brightness": 100,   // Maximum screen brightness %
    "adjustment_step": 5     // Brightness change increment
  },
  "alerts": {
    "enabled": true,
    "alert_interval_seconds": 300,     // Cooldown between alerts
    "break_reminder_minutes": 20       // Break reminder frequency
  }
}
```

## 📊 Health Metrics Explained

### Distance Monitoring
- **Safe Range**: 30-100 cm from screen
- **Too Close** (<30 cm): Increases eye strain
- **Too Far** (>100 cm): May cause poor posture

### Blink Rate
- **Normal**: 12-15 blinks per minute
- **Alert Threshold**: <5 blinks per minute
- Low blink rate indicates eye strain or focused staring

### Health Score (0-100%)
- **80-100%**: Excellent - healthy posture and habits
- **50-79%**: Good - minor issues detected
- **0-49%**: Poor - multiple health concerns

**Penalties**:
- Too close to screen: -30 points
- Too far from screen: -15 points
- Low blink rate: -25 points
- Low ambient light: -20 points

### Ambient Brightness
- Measured from webcam frame intensity
- Low light with bright screen causes eye strain
- Auto-adjusts screen brightness accordingly

## 📁 Session Logs

Logs are saved in the `logs/` directory:

```
logs/
  └── session_20251103_143022.csv
```

**CSV Format**:
```csv
timestamp,distance_cm,blink_rate,ambient_brightness,health_score
20251103_143025,45.32,8.00,75.23,85.00
20251103_143030,42.18,9.00,76.45,90.00
```

Use these logs for:
- Daily health reports
- Long-term trend analysis
- ML model training for personalized thresholds

## 🔧 Troubleshooting

### Python Version Issues
**Error**: `No matching distribution found for mediapipe`

**Solution**: MediaPipe requires Python 3.8-3.12. Check your version:
```powershell
python --version
```

If you have Python 3.13+:
1. Download Python 3.12 from [python.org](https://www.python.org/downloads/)
2. Recreate virtual environment with Python 3.12:
   ```powershell
   # Remove old venv
   Remove-Item -Recurse -Force venv
   
   # Create with Python 3.12 (adjust path as needed)
   py -3.12 -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

### Camera Not Working
```python
# Check available cameras
python -c "import cv2; print(cv2.VideoCapture(0).isOpened())"
```
Try changing `device_id` in config.json (0, 1, 2, etc.)

### Brightness Control Issues
- **Windows**: May require administrator privileges
- **Linux**: Install `ddcutil` or use X11 tools
- **MacOS**: Brightness control may have limitations

If brightness control fails, the app will still monitor and alert without auto-adjustment.

### Notification Errors
- **Linux**: Install `libnotify-bin` or `notify-send`
- **Windows**: Should work natively
- Notifications can be disabled in config.json

### Import Errors
Ensure all dependencies are installed:
```bash
pip install --upgrade -r requirements.txt
```

## 🧪 Testing

Test individual components:

```python
# Test camera
python -c "import cv2; cv2.VideoCapture(0).read()"

# Test MediaPipe
python -c "import mediapipe as mp; print('OK')"

# Test brightness control
python -c "import screen_brightness_control as sbc; print(sbc.get_brightness())"
```

## 🔮 Future Enhancements

- [ ] ML-based personalized thresholds
- [ ] Posture angle detection (head tilt, shoulder alignment)
- [ ] Multi-monitor support
- [ ] Mobile app companion
- [ ] Cloud sync for cross-device tracking
- [ ] Integration with smart home lighting
- [ ] Voice alerts option
- [ ] Gamification and health challenges

## 📄 License

This project is open-source and available for personal and educational use.

## 🤝 Contributing

Contributions are welcome! Areas for improvement:
- Calibration routines for better distance estimation
- Additional health metrics (neck angle, screen time)
- Cross-platform compatibility fixes
- Performance optimizations

## 📞 Support

For issues or questions:
- Check the troubleshooting section
- Review config.json settings
- Ensure all dependencies are installed

## 🙏 Acknowledgments

- **MediaPipe**: Google's ML framework for face mesh detection
- **OpenCV**: Computer vision library
- **screen-brightness-control**: Cross-platform brightness control

---

**Stay healthy! 👁️ 💪**

*AANKH - Because your eyes deserve better.*

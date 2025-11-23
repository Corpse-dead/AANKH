# AANKH Project - Copilot Instructions

This workspace contains the AANKH (Adjustment Algorithm for Nurturing Keen Sights and Health) system.

## Project Overview
- **Type**: Python health monitoring application
- **Platform**: Windows/Linux laptop with webcam
- **Purpose**: Monitor user posture, eye strain, and ambient brightness; automatically adjust screen settings

## Tech Stack
- Python 3.8+
- OpenCV for webcam capture
- MediaPipe for face mesh and posture detection
- screen-brightness-control for display adjustment
- plyer for system notifications
- tkinter for GUI dashboard

## Code Guidelines
- Follow PEP 8 style conventions
- Use type hints where appropriate
- Document all functions with docstrings
- Keep modules decoupled for easier testing and ML integration
- Log all health metrics with timestamps

## Project Structure
- `aankh.py` - Main application script
- `config.json` - User-adjustable parameters
- `requirements.txt` - Python dependencies
- `logs/` - Session data and metrics
- `README.md` - Installation and usage guide

"""
Robust camera handling with error recovery and reconnection logic
"""

import cv2
import platform
import time
from typing import Optional, Tuple
import numpy as np
from modules.error_handler import get_logger, safe_execute, ErrorRecovery


class CameraHandler:
    """Manages camera access with robust error handling and reconnection."""
    
    def __init__(self, device_id=0, resolution=(640, 480), max_reconnect_attempts=3):
        """
        Initialize camera handler.
        
        Args:
            device_id: Camera device index
            resolution: Tuple of (width, height)
            max_reconnect_attempts: Maximum attempts for reconnection
        """
        self.device_id = device_id
        self.resolution = resolution
        self.max_reconnect_attempts = max_reconnect_attempts
        self.logger = get_logger()
        
        self.cap = None
        self.is_initialized = False
        self.last_successful_frame_time = None
        self.reconnect_attempts = 0
        self.frame_count = 0
        
        # Initialize camera
        self._initialize_camera()
    
    @safe_execute(default_return=False, log_errors=True)
    def _initialize_camera(self) -> bool:
        """Initialize the camera with platform-specific settings."""
        self.logger.info(f"Initializing camera (device {self.device_id})...")
        
        # Use DirectShow on Windows for better compatibility
        if platform.system() == 'Windows':
            self.cap = cv2.VideoCapture(self.device_id, cv2.CAP_DSHOW)
        else:
            self.cap = cv2.VideoCapture(self.device_id)
        
        if not self.cap.isOpened():
            self.logger.error("Camera failed to open")
            self._show_camera_error_message()
            return False
        
        # Set resolution
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
        
        # Test frame capture
        ret, test_frame = self.cap.read()
        if not ret or test_frame is None:
            self.logger.error("Camera opened but cannot capture frames")
            self._show_capture_error_message()
            self.cap.release()
            return False
        
        # Log actual resolution
        actual_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.logger.info(f"Camera initialized: {actual_width}x{actual_height}")
        
        self.is_initialized = True
        self.last_successful_frame_time = time.time()
        self.reconnect_attempts = 0
        
        return True
    
    def _show_camera_error_message(self):
        """Display detailed error message for camera access issues."""
        error_msg = "\n" + "="*70 + "\n"
        error_msg += "ERROR: Cannot access camera!\n"
        error_msg += "="*70 + "\n"
        error_msg += "Possible reasons:\n"
        error_msg += "  1. Another application is using the camera\n"
        error_msg += "     (Teams, Zoom, Skype, Discord, OBS, etc.)\n"
        error_msg += "  2. Camera permissions denied in Windows Settings\n"
        error_msg += "  3. Camera disabled or disconnected\n"
        error_msg += "\nPlease close other apps using the camera and try again.\n"
        error_msg += "="*70 + "\n"
        print(error_msg)
    
    def _show_capture_error_message(self):
        """Display error message for frame capture issues."""
        error_msg = "\n" + "="*70 + "\n"
        error_msg += "ERROR: Camera opened but cannot capture frames!\n"
        error_msg += "="*70 + "\n"
        error_msg += "This might be a driver or hardware issue.\n"
        error_msg += "Try:\n"
        error_msg += "  1. Restarting your computer\n"
        error_msg += "  2. Updating camera drivers\n"
        error_msg += "  3. Checking Device Manager for camera status\n"
        error_msg += "="*70 + "\n"
        print(error_msg)
    
    @ErrorRecovery.retry_on_failure(max_attempts=3, delay=0.5)
    def read_frame(self) -> Tuple[bool, Optional[np.ndarray]]:
        """
        Read a frame from camera with error handling.
        
        Returns:
            Tuple of (success, frame)
        """
        if not self.is_initialized or self.cap is None:
            self.logger.warning("Camera not initialized, attempting to reconnect...")
            if self._reconnect():
                return self.read_frame()
            return False, None
        
        try:
            ret, frame = self.cap.read()
            
            if not ret or frame is None:
                self.logger.warning("Failed to capture frame")
                # Check if we should attempt reconnection
                if self._should_reconnect():
                    if self._reconnect():
                        return self.read_frame()
                return False, None
            
            # Successful frame capture
            self.last_successful_frame_time = time.time()
            self.frame_count += 1
            return True, frame
            
        except Exception as e:
            self.logger.error(f"Exception during frame capture: {e}", exc_info=True)
            if self._should_reconnect():
                self._reconnect()
            return False, None
    
    def _should_reconnect(self) -> bool:
        """Determine if camera reconnection should be attempted."""
        if self.last_successful_frame_time is None:
            return True
        
        # If no successful frame for 5 seconds, attempt reconnect
        time_since_last_frame = time.time() - self.last_successful_frame_time
        if time_since_last_frame > 5.0:
            self.logger.warning(f"No successful frame for {time_since_last_frame:.1f}s")
            return True
        
        return False
    
    def _reconnect(self) -> bool:
        """Attempt to reconnect to camera."""
        if self.reconnect_attempts >= self.max_reconnect_attempts:
            self.logger.error(f"Max reconnection attempts ({self.max_reconnect_attempts}) reached")
            return False
        
        self.reconnect_attempts += 1
        self.logger.info(f"Attempting camera reconnection ({self.reconnect_attempts}/{self.max_reconnect_attempts})...")
        
        # Clean up existing connection
        self.cleanup()
        
        # Wait before reconnecting
        time.sleep(1.0)
        
        # Attempt reinitialization
        success = self._initialize_camera()
        
        if success:
            self.logger.info("Camera reconnected successfully")
        else:
            self.logger.error("Camera reconnection failed")
        
        return success
    
    def get_camera_info(self) -> dict:
        """Get current camera information."""
        if not self.is_initialized or self.cap is None:
            return {
                'initialized': False,
                'device_id': self.device_id
            }
        
        return {
            'initialized': True,
            'device_id': self.device_id,
            'width': int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            'height': int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            'fps': int(self.cap.get(cv2.CAP_PROP_FPS)),
            'frame_count': self.frame_count,
            'reconnect_attempts': self.reconnect_attempts
        }
    
    def validate_camera_access(self) -> bool:
        """Validate that camera is accessible and working."""
        if not self.is_initialized or self.cap is None:
            return False
        
        if not self.cap.isOpened():
            return False
        
        # Try to read a test frame
        ret, frame = self.cap.read()
        return ret and frame is not None
    
    def cleanup(self):
        """Release camera resources."""
        if self.cap is not None:
            try:
                self.cap.release()
                self.logger.info("Camera released")
            except Exception as e:
                self.logger.error(f"Error releasing camera: {e}")
            finally:
                self.cap = None
                self.is_initialized = False
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.cleanup()
        return False


def test_camera_access(device_id=0) -> bool:
    """
    Test if camera is accessible.
    
    Args:
        device_id: Camera device index
    
    Returns:
        True if camera is accessible, False otherwise
    """
    logger = get_logger()
    logger.info(f"Testing camera access (device {device_id})...")
    
    with CameraHandler(device_id=device_id) as camera:
        if not camera.is_initialized:
            logger.error("Camera initialization failed")
            return False
        
        # Try to capture a few frames
        for i in range(5):
            ret, frame = camera.read_frame()
            if not ret:
                logger.error(f"Frame capture {i+1}/5 failed")
                return False
            time.sleep(0.1)
        
        logger.info("Camera test passed!")
        return True

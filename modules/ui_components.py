"""
UI components for AANKH application
"""

import tkinter as tk
from tkinter import ttk
from modules.error_handler import safe_execute


class PopupNotification:
    """Custom popup notification system (Dynamic Island style)."""
    
    def __init__(self, parent):
        """
        Initialize popup notification system.
        
        Args:
            parent: Parent tkinter widget
        """
        self.parent = parent
        self.popup_window = None
    
    @safe_execute(default_return=None, log_errors=True)
    def show(self, message, duration=3000, bg_color="#4CAF50", fg_color="white"):
        """
        Show a popup notification that auto-disappears.
        
        Args:
            message: Message to display
            duration: Duration in milliseconds before auto-close
            bg_color: Background color
            fg_color: Foreground (text) color
        """
        # Close existing popup if any
        if self.popup_window:
            try:
                self.popup_window.destroy()
            except:
                pass
        
        # Create new popup window
        self.popup_window = tk.Toplevel(self.parent)
        self.popup_window.overrideredirect(True)  # Remove window decorations
        
        # Create label with message
        label = tk.Label(
            self.popup_window,
            text=message,
            font=("Arial", 12, "bold"),
            bg=bg_color,
            fg=fg_color,
            padx=30,
            pady=15,
            relief="raised",
            borderwidth=3
        )
        label.pack()
        
        # Position at top center of screen
        self.popup_window.update_idletasks()
        width = self.popup_window.winfo_width()
        height = self.popup_window.winfo_height()
        screen_width = self.popup_window.winfo_screenwidth()
        x = (screen_width - width) // 2
        y = 50  # 50 pixels from top
        self.popup_window.geometry(f"+{x}+{y}")
        
        # Make it stay on top
        self.popup_window.attributes("-topmost", True)
        
        # Auto-close after duration
        self.popup_window.after(duration, lambda: self._close_popup())
    
    def _close_popup(self):
        """Close the popup window."""
        if self.popup_window:
            try:
                self.popup_window.destroy()
                self.popup_window = None
            except:
                pass


class DistanceIndicator:
    """Visual distance indicator with color gradient."""
    
    def __init__(self, parent):
        """
        Initialize distance indicator.
        
        Args:
            parent: Parent tkinter widget
        """
        self.frame = tk.Frame(parent, bg="white", relief="solid", borderwidth=2)
        
        # Title
        title = tk.Label(
            self.frame,
            text="📏 Distance Monitor",
            font=("Arial", 12, "bold"),
            bg="white"
        )
        title.pack(pady=5)
        
        # Distance value label
        self.distance_label = tk.Label(
            self.frame,
            text="-- cm",
            font=("Arial", 24, "bold"),
            bg="white"
        )
        self.distance_label.pack(pady=10)
        
        # Status label
        self.status_label = tk.Label(
            self.frame,
            text="Initializing...",
            font=("Arial", 10),
            bg="white",
            fg="gray"
        )
        self.status_label.pack(pady=5)
    
    def update(self, distance: float):
        """
        Update distance indicator with color coding.
        
        Args:
            distance: Distance in centimeters
        """
        # Color coding based on distance ranges
        if 50 <= distance <= 70:
            color = "#4CAF50"  # Green - optimal
            status = "✓ Optimal Distance"
        elif (40 <= distance < 50) or (70 < distance <= 85):
            color = "#FFC107"  # Yellow - acceptable
            status = "⚠ Acceptable"
        else:
            color = "#F44336"  # Red - bad
            if distance < 40:
                status = "❌ Too Close!"
            else:
                status = "❌ Too Far!"
        
        # Update labels
        self.distance_label.config(text=f"{distance:.1f} cm", fg=color)
        self.status_label.config(text=status, fg=color)
        self.frame.config(bg=color)
        
        # Update title background
        for widget in self.frame.winfo_children():
            if isinstance(widget, tk.Label):
                widget.config(bg=color if widget == self.distance_label or widget == self.status_label else "white")


class MetricsDisplay:
    """Display session metrics and statistics."""
    
    def __init__(self, parent):
        """
        Initialize metrics display.
        
        Args:
            parent: Parent tkinter widget
        """
        self.frame = tk.Frame(parent, bg="white", relief="solid", borderwidth=2)
        
        # Title
        title = tk.Label(
            self.frame,
            text="📊 Session Metrics",
            font=("Arial", 12, "bold"),
            bg="lightgray"
        )
        title.pack(fill=tk.X, pady=2)
        
        # Metrics container
        metrics_container = tk.Frame(self.frame, bg="white")
        metrics_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create metric labels
        self.metrics = {}
        self._create_metric(metrics_container, "session_time", "⏱ Session Time:", "00:00:00", 0)
        self._create_metric(metrics_container, "avg_distance", "📏 Avg Distance:", "-- cm", 1)
        self._create_metric(metrics_container, "ambient", "💡 Ambient:", "-- lux", 2)
        self._create_metric(metrics_container, "eyes", "👁 Eyes Detected:", "--", 3)
    
    def _create_metric(self, parent, key, label_text, default_value, row):
        """Create a metric row."""
        label = tk.Label(
            parent,
            text=label_text,
            font=("Arial", 10),
            bg="white",
            anchor="w"
        )
        label.grid(row=row, column=0, sticky="w", pady=2)
        
        value = tk.Label(
            parent,
            text=default_value,
            font=("Arial", 10, "bold"),
            bg="white",
            anchor="e"
        )
        value.grid(row=row, column=1, sticky="e", pady=2)
        
        self.metrics[key] = value
    
    def update(self, session_time, avg_distance, ambient, eyes_detected):
        """Update all metrics."""
        self.metrics["session_time"].config(text=session_time)
        self.metrics["avg_distance"].config(text=f"{avg_distance:.1f} cm" if avg_distance else "-- cm")
        self.metrics["ambient"].config(text=f"{ambient:.0f} lux" if ambient else "-- lux")
        self.metrics["eyes"].config(text=str(eyes_detected) if eyes_detected is not None else "--")


class StatusBar:
    """Application status bar."""
    
    def __init__(self, parent):
        """
        Initialize status bar.
        
        Args:
            parent: Parent tkinter widget
        """
        self.frame = tk.Frame(parent, bg="lightgray", relief="sunken", borderwidth=1)
        
        # Status label
        self.status_label = tk.Label(
            self.frame,
            text="Ready",
            font=("Arial", 9),
            bg="lightgray",
            anchor="w"
        )
        self.status_label.pack(side=tk.LEFT, padx=5)
        
        # FPS label
        self.fps_label = tk.Label(
            self.frame,
            text="FPS: --",
            font=("Arial", 9),
            bg="lightgray",
            anchor="e"
        )
        self.fps_label.pack(side=tk.RIGHT, padx=5)
    
    def update_status(self, message):
        """Update status message."""
        self.status_label.config(text=message)
    
    def update_fps(self, fps):
        """Update FPS display."""
        self.fps_label.config(text=f"FPS: {fps:.1f}")


def create_button(parent, text, command, bg_color="#2196F3", fg_color="white", **kwargs):
    """
    Create a styled button.
    
    Args:
        parent: Parent widget
        text: Button text
        command: Button command
        bg_color: Background color
        fg_color: Foreground color
        **kwargs: Additional button options
    
    Returns:
        tk.Button instance
    """
    return tk.Button(
        parent,
        text=text,
        command=command,
        font=("Arial", 11, "bold"),
        bg=bg_color,
        fg=fg_color,
        activebackground=bg_color,
        activeforeground=fg_color,
        relief="raised",
        borderwidth=3,
        padx=20,
        pady=10,
        cursor="hand2",
        **kwargs
    )

"""
Performance optimization utilities for AANKH
Threading, memory management, and resource optimization
"""

import threading
import queue
import time
import gc
from typing import Callable, Any, Optional
from contextlib import contextmanager
import psutil
import os


class CameraProcessingThread(threading.Thread):
    """Dedicated thread for camera frame processing to prevent UI blocking."""
    
    def __init__(self, process_func: Callable, name="CameraThread"):
        super().__init__(name=name, daemon=True)
        self.process_func = process_func
        self.running = False
        self.frame_queue = queue.Queue(maxsize=2)  # Limit queue size to prevent memory buildup
        self.result_queue = queue.Queue(maxsize=2)
        self._lock = threading.Lock()
    
    def run(self):
        """Main thread loop."""
        self.running = True
        while self.running:
            try:
                # Get frame from queue (timeout to check running flag)
                frame = self.frame_queue.get(timeout=0.1)
                
                # Process frame
                result = self.process_func(frame)
                
                # Put result (non-blocking, discard if queue full)
                try:
                    self.result_queue.put_nowait(result)
                except queue.Full:
                    # Discard old result
                    try:
                        self.result_queue.get_nowait()
                        self.result_queue.put_nowait(result)
                    except:
                        pass
                
            except queue.Empty:
                continue
            except Exception as e:
                from modules.error_handler import get_logger
                get_logger().error(f"Error in camera thread: {e}", exc_info=True)
    
    def add_frame(self, frame):
        """Add frame for processing (non-blocking)."""
        try:
            self.frame_queue.put_nowait(frame)
        except queue.Full:
            # Skip frame if queue is full (better than blocking)
            try:
                self.frame_queue.get_nowait()  # Remove old frame
                self.frame_queue.put_nowait(frame)  # Add new frame
            except:
                pass
    
    def get_result(self) -> Optional[Any]:
        """Get processed result (non-blocking)."""
        try:
            return self.result_queue.get_nowait()
        except queue.Empty:
            return None
    
    def stop(self):
        """Stop the thread."""
        self.running = False


class MemoryManager:
    """Monitor and manage memory usage."""
    
    def __init__(self, warning_threshold_mb=500, critical_threshold_mb=1000):
        self.warning_threshold = warning_threshold_mb * 1024 * 1024  # Convert to bytes
        self.critical_threshold = critical_threshold_mb * 1024 * 1024
        self.process = psutil.Process(os.getpid())
        self.last_gc_time = time.time()
        self.gc_interval = 30  # Run GC every 30 seconds max
    
    def get_memory_usage(self) -> float:
        """Get current memory usage in MB."""
        return self.process.memory_info().rss / 1024 / 1024
    
    def check_memory(self) -> str:
        """Check memory status and return status string."""
        usage = self.process.memory_info().rss
        
        if usage > self.critical_threshold:
            return "critical"
        elif usage > self.warning_threshold:
            return "warning"
        return "normal"
    
    def cleanup_if_needed(self):
        """Run garbage collection if needed."""
        current_time = time.time()
        
        if current_time - self.last_gc_time > self.gc_interval:
            status = self.check_memory()
            
            if status in ["warning", "critical"]:
                from modules.error_handler import get_logger
                get_logger().warning(f"High memory usage detected: {self.get_memory_usage():.1f}MB. Running GC...")
                gc.collect()
                self.last_gc_time = current_time
                get_logger().info(f"Memory after GC: {self.get_memory_usage():.1f}MB")


class PerformanceMonitor:
    """Monitor application performance metrics."""
    
    def __init__(self):
        self.frame_times = []
        self.max_samples = 100
        self.start_time = None
    
    @contextmanager
    def measure_time(self, operation_name: str = ""):
        """Context manager to measure execution time."""
        start = time.time()
        try:
            yield
        finally:
            elapsed = time.time() - start
            self.frame_times.append(elapsed)
            
            # Keep only recent samples
            if len(self.frame_times) > self.max_samples:
                self.frame_times = self.frame_times[-self.max_samples:]
            
            # Log slow operations
            if elapsed > 0.1:  # 100ms threshold
                from modules.error_handler import get_logger
                get_logger().warning(f"Slow operation '{operation_name}': {elapsed*1000:.1f}ms")
    
    def get_average_fps(self) -> float:
        """Calculate average FPS from recent frame times."""
        if not self.frame_times:
            return 0.0
        
        avg_time = sum(self.frame_times) / len(self.frame_times)
        if avg_time > 0:
            return 1.0 / avg_time
        return 0.0
    
    def get_stats(self) -> dict:
        """Get performance statistics."""
        if not self.frame_times:
            return {
                'avg_fps': 0,
                'min_fps': 0,
                'max_fps': 0,
                'avg_frame_time_ms': 0
            }
        
        avg_time = sum(self.frame_times) / len(self.frame_times)
        min_time = min(self.frame_times)
        max_time = max(self.frame_times)
        
        return {
            'avg_fps': 1.0 / avg_time if avg_time > 0 else 0,
            'min_fps': 1.0 / max_time if max_time > 0 else 0,
            'max_fps': 1.0 / min_time if min_time > 0 else 0,
            'avg_frame_time_ms': avg_time * 1000
        }


class ResourceOptimizer:
    """Optimize resource usage based on conditions."""
    
    @staticmethod
    def get_optimal_frame_interval(cpu_percent: float) -> int:
        """Get optimal frame processing interval based on CPU usage."""
        if cpu_percent > 80:
            return 50  # 20 FPS
        elif cpu_percent > 60:
            return 40  # 25 FPS
        else:
            return 30  # 33 FPS
    
    @staticmethod
    def should_skip_frame(frame_count: int, cpu_percent: float) -> bool:
        """Determine if frame should be skipped based on system load."""
        if cpu_percent > 90:
            # Skip 2 out of 3 frames
            return frame_count % 3 != 0
        elif cpu_percent > 80:
            # Skip every other frame
            return frame_count % 2 != 0
        return False


# Global instances
_memory_manager = None
_performance_monitor = None

def get_memory_manager() -> MemoryManager:
    """Get global memory manager instance."""
    global _memory_manager
    if _memory_manager is None:
        _memory_manager = MemoryManager()
    return _memory_manager

def get_performance_monitor() -> PerformanceMonitor:
    """Get global performance monitor instance."""
    global _performance_monitor
    if _performance_monitor is None:
        _performance_monitor = PerformanceMonitor()
    return _performance_monitor

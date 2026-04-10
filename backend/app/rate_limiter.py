import time
import asyncio
from collections import deque

class RateLimiter:
    def __init__(self, max_requests: int, time_window: float = 1.0):
        """
        Rate limiter
        
        - **max_requests**: Maximum number of requests allowed in the time window
        - **time_window**: Time window size (seconds)
        """
        self.max_requests = max_requests
        self.time_window = time_window
        self.request_times = deque()
        self.lock = asyncio.Lock()
    
    async def acquire(self):
        """
        Acquire execution permission, wait if rate limit is exceeded
        """
        async with self.lock:
            current_time = time.time()
            
            # Remove requests outside the time window
            while self.request_times and current_time - self.request_times[0] > self.time_window:
                self.request_times.popleft()
            
            # Check if rate limit is exceeded
            if len(self.request_times) >= self.max_requests:
                # Calculate wait time
                oldest_time = self.request_times[0]
                wait_time = self.time_window - (current_time - oldest_time)
                if wait_time > 0:
                    await asyncio.sleep(wait_time)
            
            # Record request time
            self.request_times.append(time.time())

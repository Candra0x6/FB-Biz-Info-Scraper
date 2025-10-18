"""
Delay Manager - Rate limiting and anti-blocking delays.

Provides randomized delays, exponential backoff, and smart delays to reduce
the risk of being detected and blocked by Google and Facebook.
"""

import logging
import time
import random
from typing import Optional

from config.settings import Settings

logger = logging.getLogger(__name__)


class DelayManager:
    """
    Manages delays between requests to avoid detection and blocking.
    
    Features:
    - Random delays within configured range
    - Exponential backoff for retries
    - Smart delays based on request count
    - Batch rest periods
    - Request counting and tracking
    """
    
    def __init__(
        self,
        min_delay: float = None,
        max_delay: float = None,
        batch_size: int = None,
        batch_rest_delay: int = None
    ):
        """
        Initialize delay manager.
        
        Args:
            min_delay: Minimum delay in seconds
            max_delay: Maximum delay in seconds
            batch_size: Number of requests before long rest
            batch_rest_delay: Rest duration after batch in seconds
        """
        self.min_delay = min_delay if min_delay is not None else Settings.MIN_DELAY
        self.max_delay = max_delay if max_delay is not None else Settings.MAX_DELAY
        self.batch_size = batch_size if batch_size is not None else Settings.BATCH_SIZE
        self.batch_rest_delay = (
            batch_rest_delay if batch_rest_delay is not None 
            else Settings.BATCH_REST_DELAY
        )
        
        self.request_count = 0
        self.total_delay_time = 0.0
        self.start_time = time.time()
        
        logger.info(
            f"DelayManager initialized: min={self.min_delay}s, max={self.max_delay}s, "
            f"batch_size={self.batch_size}, batch_rest={self.batch_rest_delay}s"
        )
    
    def random_delay(
        self,
        min_sec: Optional[float] = None,
        max_sec: Optional[float] = None,
        reason: str = "Request"
    ) -> float:
        """
        Apply a random delay within the specified range.
        
        Args:
            min_sec: Minimum delay (uses default if None)
            max_sec: Maximum delay (uses default if None)
            reason: Reason for delay (for logging)
            
        Returns:
            Actual delay time in seconds
        """
        min_sec = min_sec if min_sec is not None else self.min_delay
        max_sec = max_sec if max_sec is not None else self.max_delay
        
        # Ensure min <= max
        if min_sec > max_sec:
            min_sec, max_sec = max_sec, min_sec
        
        delay = random.uniform(min_sec, max_sec)
        
        logger.debug(f"{reason}: Delaying for {delay:.2f}s")
        time.sleep(delay)
        
        self.request_count += 1
        self.total_delay_time += delay
        
        return delay
    
    def exponential_backoff(
        self,
        attempt: int,
        base_delay: float = 1.0,
        max_backoff: float = 60.0,
        reason: str = "Retry"
    ) -> float:
        """
        Apply exponential backoff delay for retries.
        
        Args:
            attempt: Retry attempt number (1-based)
            base_delay: Base delay in seconds
            max_backoff: Maximum backoff time in seconds
            reason: Reason for backoff (for logging)
            
        Returns:
            Actual delay time in seconds
        """
        # Calculate exponential backoff: base_delay * 2^(attempt-1)
        delay = min(base_delay * (2 ** (attempt - 1)), max_backoff)
        
        # Add some jitter (±20%)
        jitter = delay * random.uniform(-0.2, 0.2)
        delay = max(0.1, delay + jitter)
        
        logger.info(f"{reason} (attempt {attempt}): Backing off for {delay:.2f}s")
        time.sleep(delay)
        
        self.total_delay_time += delay
        
        return delay
    
    def smart_delay(self, reason: str = "Smart delay") -> float:
        """
        Apply a smart delay based on request count.
        
        Adds extra delay after every batch_size requests to reduce
        detection risk.
        
        Args:
            reason: Reason for delay (for logging)
            
        Returns:
            Actual delay time in seconds
        """
        # Check if we've reached a batch milestone
        if self.request_count > 0 and self.request_count % self.batch_size == 0:
            logger.info(
                f"Batch milestone reached ({self.request_count} requests). "
                f"Taking long rest: {self.batch_rest_delay}s"
            )
            time.sleep(self.batch_rest_delay)
            self.total_delay_time += self.batch_rest_delay
            return self.batch_rest_delay
        else:
            # Regular random delay
            return self.random_delay(reason=reason)
    
    def scroll_delay(self) -> float:
        """
        Apply delay for page scrolling.
        
        Returns:
            Actual delay time in seconds
        """
        delay = Settings.SCROLL_PAUSE_TIME + random.uniform(0, 1)
        logger.debug(f"Scroll delay: {delay:.2f}s")
        time.sleep(delay)
        self.total_delay_time += delay
        return delay
    
    def short_delay(self, reason: str = "Short delay") -> float:
        """
        Apply a short delay (0.5-2 seconds).
        
        Args:
            reason: Reason for delay
            
        Returns:
            Actual delay time in seconds
        """
        return self.random_delay(min_sec=0.5, max_sec=2.0, reason=reason)
    
    def medium_delay(self, reason: str = "Medium delay") -> float:
        """
        Apply a medium delay (2-5 seconds).
        
        Args:
            reason: Reason for delay
            
        Returns:
            Actual delay time in seconds
        """
        return self.random_delay(min_sec=2.0, max_sec=5.0, reason=reason)
    
    def long_delay(self, reason: str = "Long delay") -> float:
        """
        Apply a long delay (5-10 seconds).
        
        Args:
            reason: Reason for delay
            
        Returns:
            Actual delay time in seconds
        """
        return self.random_delay(min_sec=5.0, max_sec=10.0, reason=reason)
    
    def reset_count(self) -> None:
        """Reset request counter."""
        logger.info(f"Resetting delay counter (was {self.request_count})")
        self.request_count = 0
    
    def get_stats(self) -> dict:
        """
        Get delay statistics.
        
        Returns:
            Dictionary with delay statistics
        """
        elapsed_time = time.time() - self.start_time
        avg_delay = (
            self.total_delay_time / self.request_count 
            if self.request_count > 0 
            else 0
        )
        
        return {
            'request_count': self.request_count,
            'total_delay_time': round(self.total_delay_time, 2),
            'average_delay': round(avg_delay, 2),
            'elapsed_time': round(elapsed_time, 2),
            'active_time': round(elapsed_time - self.total_delay_time, 2),
            'delay_percentage': (
                round((self.total_delay_time / elapsed_time) * 100, 2)
                if elapsed_time > 0
                else 0
            )
        }
    
    def print_stats(self) -> None:
        """Print delay statistics to console."""
        stats = self.get_stats()
        print("\n" + "=" * 50)
        print("Delay Manager Statistics")
        print("=" * 50)
        print(f"Total requests: {stats['request_count']}")
        print(f"Total delay time: {stats['total_delay_time']}s")
        print(f"Average delay: {stats['average_delay']}s")
        print(f"Total elapsed time: {stats['elapsed_time']}s")
        print(f"Active time: {stats['active_time']}s")
        print(f"Time spent delaying: {stats['delay_percentage']}%")
        print("=" * 50 + "\n")
    
    def __repr__(self) -> str:
        """String representation."""
        return (
            f"DelayManager(min={self.min_delay}s, max={self.max_delay}s, "
            f"requests={self.request_count})"
        )

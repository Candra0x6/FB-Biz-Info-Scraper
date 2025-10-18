"""
Unit tests for delay_manager module.
"""

import pytest
import time
from src.utils.delay_manager import DelayManager


class TestDelayManager:
    """Test DelayManager class."""
    
    def test_initialization(self):
        """Test delay manager initialization."""
        dm = DelayManager()
        assert dm.min_delay > 0
        assert dm.max_delay > 0
        assert dm.min_delay <= dm.max_delay
        assert dm.request_count == 0
        assert dm.total_delay_time == 0.0
    
    def test_initialization_custom(self):
        """Test initialization with custom values."""
        dm = DelayManager(min_delay=1.0, max_delay=2.0, batch_size=5)
        assert dm.min_delay == 1.0
        assert dm.max_delay == 2.0
        assert dm.batch_size == 5
    
    def test_random_delay(self):
        """Test random delay."""
        dm = DelayManager(min_delay=0.1, max_delay=0.2)
        
        start = time.time()
        delay = dm.random_delay()
        elapsed = time.time() - start
        
        assert 0.1 <= delay <= 0.2
        assert elapsed >= 0.1
        assert dm.request_count == 1
        assert dm.total_delay_time >= 0.1
    
    def test_random_delay_custom_range(self):
        """Test random delay with custom range."""
        dm = DelayManager()
        
        start = time.time()
        delay = dm.random_delay(min_sec=0.05, max_sec=0.1)
        elapsed = time.time() - start
        
        assert 0.05 <= delay <= 0.1
        assert elapsed >= 0.05
    
    def test_exponential_backoff(self):
        """Test exponential backoff."""
        dm = DelayManager()
        
        # Test increasing delays
        delay1 = dm.exponential_backoff(1, base_delay=0.1, max_backoff=5.0)
        delay2 = dm.exponential_backoff(2, base_delay=0.1, max_backoff=5.0)
        delay3 = dm.exponential_backoff(3, base_delay=0.1, max_backoff=5.0)
        
        # Each should be roughly double (with jitter)
        assert delay1 < delay2 < delay3
    
    def test_exponential_backoff_max(self):
        """Test exponential backoff respects maximum."""
        dm = DelayManager()
        
        # Large attempt number should cap at max_backoff
        delay = dm.exponential_backoff(10, base_delay=0.1, max_backoff=0.5)
        assert delay <= 0.6  # max_backoff + jitter
    
    def test_short_delay(self):
        """Test short delay."""
        dm = DelayManager()
        
        start = time.time()
        delay = dm.short_delay()
        elapsed = time.time() - start
        
        assert 0.5 <= delay <= 2.0
        assert elapsed >= 0.5
    
    def test_medium_delay(self):
        """Test medium delay."""
        dm = DelayManager()
        
        start = time.time()
        delay = dm.medium_delay()
        elapsed = time.time() - start
        
        assert 2.0 <= delay <= 5.0
        assert elapsed >= 2.0
    
    def test_long_delay(self):
        """Test long delay."""
        dm = DelayManager()
        
        start = time.time()
        delay = dm.long_delay()
        elapsed = time.time() - start
        
        assert 5.0 <= delay <= 10.0
        assert elapsed >= 5.0
    
    def test_smart_delay_regular(self):
        """Test smart delay for regular requests."""
        dm = DelayManager(min_delay=0.1, max_delay=0.2, batch_size=10)
        
        # First few requests should use regular delay
        for i in range(5):
            delay = dm.smart_delay()
            assert 0.1 <= delay <= 0.2
    
    def test_smart_delay_batch(self):
        """Test smart delay at batch milestone."""
        dm = DelayManager(
            min_delay=0.05,
            max_delay=0.1,
            batch_size=3,
            batch_rest_delay=0.5
        )
        
        # Fill up to batch size
        dm.smart_delay()  # 1
        dm.smart_delay()  # 2
        
        # Next should trigger batch rest
        start = time.time()
        delay = dm.smart_delay()  # 3 - triggers batch rest
        elapsed = time.time() - start
        
        assert delay >= 0.5
        assert elapsed >= 0.5
    
    def test_scroll_delay(self):
        """Test scroll delay."""
        dm = DelayManager()
        
        start = time.time()
        delay = dm.scroll_delay()
        elapsed = time.time() - start
        
        # Scroll delay is SCROLL_PAUSE_TIME + 0-1 random
        assert delay >= 2.0  # Settings.SCROLL_PAUSE_TIME default
        assert elapsed >= 2.0
    
    def test_reset_count(self):
        """Test resetting request count."""
        dm = DelayManager(min_delay=0.01, max_delay=0.02)
        
        dm.random_delay()
        dm.random_delay()
        assert dm.request_count == 2
        
        dm.reset_count()
        assert dm.request_count == 0
        # total_delay_time should NOT reset
        assert dm.total_delay_time > 0
    
    def test_get_stats(self):
        """Test getting delay statistics."""
        dm = DelayManager(min_delay=0.05, max_delay=0.1)
        
        dm.random_delay()
        dm.random_delay()
        dm.random_delay()
        
        stats = dm.get_stats()
        assert stats['request_count'] == 3
        assert stats['total_delay_time'] > 0
        assert stats['average_delay'] > 0
        assert stats['elapsed_time'] > 0
        assert 0 <= stats['delay_percentage'] <= 100
    
    def test_get_stats_empty(self):
        """Test stats with no requests."""
        dm = DelayManager()
        
        stats = dm.get_stats()
        assert stats['request_count'] == 0
        assert stats['total_delay_time'] == 0
        assert stats['average_delay'] == 0
    
    def test_print_stats(self, capsys):
        """Test printing statistics."""
        dm = DelayManager(min_delay=0.01, max_delay=0.02)
        dm.random_delay()
        
        dm.print_stats()
        captured = capsys.readouterr()
        
        assert "Delay Manager Statistics" in captured.out
        assert "Total requests:" in captured.out
        assert "Total delay time:" in captured.out
    
    def test_repr(self):
        """Test string representation."""
        dm = DelayManager(min_delay=2.0, max_delay=6.0)
        repr_str = repr(dm)
        
        assert "DelayManager" in repr_str
        assert "min=2.0s" in repr_str
        assert "max=6.0s" in repr_str
        assert "requests=0" in repr_str


class TestDelayManagerIntegration:
    """Integration tests for DelayManager."""
    
    def test_multiple_delays(self):
        """Test multiple delays in sequence."""
        dm = DelayManager(min_delay=0.01, max_delay=0.02)
        
        for _ in range(5):
            dm.random_delay()
        
        assert dm.request_count == 5
        assert dm.total_delay_time >= 0.05  # At least 5 * min_delay
    
    def test_batch_processing(self):
        """Test batch processing with rest periods."""
        dm = DelayManager(
            min_delay=0.01,
            max_delay=0.02,
            batch_size=3,
            batch_rest_delay=0.1
        )
        
        start = time.time()
        
        # Process two batches
        for _ in range(6):
            dm.smart_delay()
        
        elapsed = time.time() - start
        
        # Should have at least 2 batch rest periods
        assert elapsed >= 0.2  # 2 * batch_rest_delay
        assert dm.request_count == 6


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

"""
Tests for queue manager
"""

import pytest
import asyncio
from src.core.queue_manager import QueueManager


class TestQueueManager:
    """Test cases for QueueManager"""

    @pytest.fixture
    def queue_manager(self):
        """Create a QueueManager instance for testing"""
        return QueueManager(max_size=10)

    @pytest.mark.asyncio
    async def test_queue_initialization(self, queue_manager):
        """Test queue is initialized empty"""
        assert queue_manager.is_empty
        assert len(queue_manager) == 0

    @pytest.mark.asyncio
    async def test_add_track(self, queue_manager):
        """Test adding tracks to queue"""
        # Mock track object
        mock_track = type('Track', (), {'title': 'Test Song'})()

        result = await queue_manager.put(mock_track)
        assert result is True
        assert not queue_manager.is_empty
        assert len(queue_manager) == 1

    @pytest.mark.asyncio
    async def test_get_track(self, queue_manager):
        """Test getting tracks from queue"""
        # Add a mock track
        mock_track = type('Track', (), {'title': 'Test Song'})()
        await queue_manager.put(mock_track)

        # Get the track
        track = await queue_manager.get()
        assert track is not None
        assert track.title == 'Test Song'
        assert queue_manager.is_empty

    @pytest.mark.asyncio
    async def test_peek_track(self, queue_manager):
        """Test peeking at tracks without removing them"""
        mock_track = type('Track', (), {'title': 'Test Song'})()
        await queue_manager.put(mock_track)

        # Peek should not remove the track
        track = await queue_manager.peek()
        assert track is not None
        assert not queue_manager.is_empty

    @pytest.mark.asyncio
    async def test_queue_max_size(self, queue_manager):
        """Test queue respects max size"""
        # Try to add more tracks than max_size
        for i in range(15):
            mock_track = type('Track', (), {'title': f'Song {i}'})()
            result = await queue_manager.put(mock_track)

            if i < 10:
                assert result is True
            else:
                assert result is False

    @pytest.mark.asyncio
    async def test_remove_track(self, queue_manager):
        """Test removing tracks by index"""
        # Add multiple tracks
        for i in range(3):
            mock_track = type('Track', (), {'title': f'Song {i}'})()
            await queue_manager.put(mock_track)

        # Remove middle track
        removed = await queue_manager.remove(1)
        assert removed is not None
        assert len(queue_manager) == 2

    @pytest.mark.asyncio
    async def test_clear_queue(self, queue_manager):
        """Test clearing the queue"""
        # Add tracks
        for i in range(5):
            mock_track = type('Track', (), {'title': f'Song {i}'})()
            await queue_manager.put(mock_track)

        # Clear queue
        await queue_manager.clear()
        assert queue_manager.is_empty


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

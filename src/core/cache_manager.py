"""
Cache manager for KazeBeats
Handles file caching for audio tracks with size management and LRU eviction
"""

import os
import asyncio
import hashlib
import time
import shutil
from pathlib import Path
from typing import Optional, Dict, Any
from collections import OrderedDict
import aiofiles


class CacheManager:
    """Manages file caching for audio tracks with size limits"""

    def __init__(self, max_size_mb: int = 500, cache_dir: str = "cache/preload"):
        """
        Initialize cache manager

        Args:
            max_size_mb: Maximum cache size in megabytes
            cache_dir: Directory to store cached files
        """
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        # LRU cache metadata
        self._cache_metadata: OrderedDict[str, Dict[str, Any]] = OrderedDict()
        self._total_size = 0
        self._lock = asyncio.Lock()

        # Initialize cache from disk
        self._initialize_cache()

    def _initialize_cache(self):
        """Load existing cache files and metadata"""
        if not self.cache_dir.exists():
            return

        for file_path in self.cache_dir.iterdir():
            if file_path.is_file():
                stat = file_path.stat()
                self._cache_metadata[file_path.name] = {
                    "path": str(file_path),
                    "size": stat.st_size,
                    "accessed": stat.st_atime,
                    "created": stat.st_ctime
                }
                self._total_size += stat.st_size

    def _get_cache_key(self, url: str) -> str:
        """Generate cache key from URL"""
        return hashlib.md5(url.encode()).hexdigest()

    async def get(self, url: str) -> Optional[str]:
        """
        Get cached file path for URL

        Args:
            url: URL or identifier for the cached item

        Returns:
            File path if cached, None otherwise
        """
        async with self._lock:
            cache_key = self._get_cache_key(url)

            if cache_key not in self._cache_metadata:
                return None

            # Update access time (LRU)
            metadata = self._cache_metadata.pop(cache_key)
            metadata["accessed"] = time.time()
            self._cache_metadata[cache_key] = metadata

            # Update file access time
            file_path = Path(metadata["path"])
            if file_path.exists():
                os.utime(file_path, (metadata["accessed"], metadata["created"]))
                return str(file_path)
            else:
                # File was deleted, remove from metadata
                self._total_size -= metadata["size"]
                del self._cache_metadata[cache_key]
                return None

    async def put(self, url: str, file_path: str) -> bool:
        """
        Add file to cache

        Args:
            url: URL or identifier for the item
            file_path: Path to file to cache

        Returns:
            True if cached successfully, False otherwise
        """
        async with self._lock:
            source_path = Path(file_path)
            if not source_path.exists():
                return False

            file_size = source_path.stat().st_size
            cache_key = self._get_cache_key(url)

            # Check if already cached
            if cache_key in self._cache_metadata:
                return True

            # Evict old files if necessary
            await self._evict_if_needed(file_size)

            # Copy file to cache
            dest_path = self.cache_dir / cache_key
            try:
                shutil.copy2(str(source_path), str(dest_path))

                # Update metadata
                stat = dest_path.stat()
                self._cache_metadata[cache_key] = {
                    "path": str(dest_path),
                    "size": file_size,
                    "accessed": time.time(),
                    "created": stat.st_ctime
                }
                self._total_size += file_size
                return True

            except Exception:
                return False

    async def _evict_if_needed(self, new_file_size: int):
        """Evict old files if needed to make room"""
        # Check if we need to evict
        while self._total_size + new_file_size > self.max_size_bytes and self._cache_metadata:
            # Remove oldest (LRU)
            cache_key, metadata = self._cache_metadata.popitem(last=False)
            file_path = Path(metadata["path"])

            if file_path.exists():
                try:
                    file_path.unlink()
                    self._total_size -= metadata["size"]
                except Exception:
                    pass

    async def remove(self, url: str) -> bool:
        """
        Remove item from cache

        Args:
            url: URL or identifier for the item

        Returns:
            True if removed, False if not found
        """
        async with self._lock:
            cache_key = self._get_cache_key(url)

            if cache_key not in self._cache_metadata:
                return False

            metadata = self._cache_metadata.pop(cache_key)
            file_path = Path(metadata["path"])

            if file_path.exists():
                try:
                    file_path.unlink()
                    self._total_size -= metadata["size"]
                except Exception:
                    pass

            return True

    def clear(self):
        """Clear all cached files"""
        try:
            # Remove all files
            for cache_key, metadata in self._cache_metadata.items():
                file_path = Path(metadata["path"])
                if file_path.exists():
                    try:
                        file_path.unlink()
                    except Exception:
                        pass

            # Reset metadata
            self._cache_metadata.clear()
            self._total_size = 0

        except Exception:
            pass

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return {
            "total_files": len(self._cache_metadata),
            "total_size_mb": self._total_size / (1024 * 1024),
            "max_size_mb": self.max_size_bytes / (1024 * 1024),
            "usage_percent": (self._total_size / self.max_size_bytes * 100) if self.max_size_bytes > 0 else 0,
            "cache_dir": str(self.cache_dir)
        }

    async def cleanup_old_files(self, max_age_hours: int = 24):
        """
        Remove files older than specified age

        Args:
            max_age_hours: Maximum age in hours
        """
        async with self._lock:
            current_time = time.time()
            max_age_seconds = max_age_hours * 3600

            to_remove = []
            for cache_key, metadata in self._cache_metadata.items():
                age = current_time - metadata["created"]
                if age > max_age_seconds:
                    to_remove.append(cache_key)

            for cache_key in to_remove:
                metadata = self._cache_metadata.pop(cache_key)
                file_path = Path(metadata["path"])
                if file_path.exists():
                    try:
                        file_path.unlink()
                        self._total_size -= metadata["size"]
                    except Exception:
                        pass

    def __len__(self) -> int:
        """Get number of cached items"""
        return len(self._cache_metadata)

    def __contains__(self, url: str) -> bool:
        """Check if URL is cached"""
        cache_key = self._get_cache_key(url)
        return cache_key in self._cache_metadata

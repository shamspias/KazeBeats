"""
Audio processing utilities for KazeBeats
Handles audio format conversion, effects, and normalization
"""

import asyncio
import subprocess
import os
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
import json


class AudioProcessor:
    """Audio processing and conversion utilities"""

    def __init__(self, ffmpeg_path: str = "ffmpeg", ffprobe_path: str = "ffprobe"):
        """
        Initialize audio processor

        Args:
            ffmpeg_path: Path to ffmpeg executable
            ffprobe_path: Path to ffprobe executable
        """
        self.ffmpeg_path = ffmpeg_path
        self.ffprobe_path = ffprobe_path

    async def get_audio_info(self, file_path: str) -> Optional[Dict[str, Any]]:
        """
        Get audio file information using ffprobe

        Args:
            file_path: Path to audio file

        Returns:
            Dictionary with audio metadata or None if failed
        """
        if not os.path.exists(file_path):
            return None

        try:
            cmd = [
                self.ffprobe_path,
                "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                "-show_streams",
                file_path
            ]

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            if process.returncode == 0:
                data = json.loads(stdout.decode())

                # Extract relevant audio information
                audio_stream = next(
                    (s for s in data.get('streams', []) if s.get('codec_type') == 'audio'),
                    None
                )

                if audio_stream and 'format' in data:
                    return {
                        'duration': float(data['format'].get('duration', 0)),
                        'bitrate': int(data['format'].get('bit_rate', 0)) // 1000,  # Convert to kbps
                        'sample_rate': int(audio_stream.get('sample_rate', 0)),
                        'channels': int(audio_stream.get('channels', 0)),
                        'codec': audio_stream.get('codec_name', 'unknown'),
                        'format': data['format'].get('format_name', 'unknown'),
                        'size': int(data['format'].get('size', 0))
                    }

            return None

        except Exception:
            return None

    async def convert_audio(
        self,
        input_path: str,
        output_path: str,
        bitrate: int = 320,
        sample_rate: int = 48000,
        channels: int = 2,
        codec: str = "libopus"
    ) -> bool:
        """
        Convert audio file to specified format

        Args:
            input_path: Input audio file path
            output_path: Output audio file path
            bitrate: Target bitrate in kbps
            sample_rate: Target sample rate in Hz
            channels: Number of audio channels
            codec: Audio codec to use

        Returns:
            True if conversion successful, False otherwise
        """
        if not os.path.exists(input_path):
            return False

        try:
            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            cmd = [
                self.ffmpeg_path,
                "-i", input_path,
                "-c:a", codec,
                "-b:a", f"{bitrate}k",
                "-ar", str(sample_rate),
                "-ac", str(channels),
                "-y",  # Overwrite output file
                output_path
            ]

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            await process.communicate()

            return process.returncode == 0 and os.path.exists(output_path)

        except Exception:
            return False

    async def normalize_audio(self, input_path: str, output_path: str, target_db: float = -20.0) -> bool:
        """
        Normalize audio levels

        Args:
            input_path: Input audio file path
            output_path: Output audio file path
            target_db: Target volume in dB

        Returns:
            True if normalization successful, False otherwise
        """
        if not os.path.exists(input_path):
            return False

        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            # First pass: analyze audio
            cmd_analyze = [
                self.ffmpeg_path,
                "-i", input_path,
                "-af", f"volumedetect",
                "-f", "null",
                "-"
            ]

            process = await asyncio.create_subprocess_exec(
                *cmd_analyze,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            _, stderr = await process.communicate()

            # Second pass: apply normalization
            cmd_normalize = [
                self.ffmpeg_path,
                "-i", input_path,
                "-af", f"loudnorm=I={target_db}",
                "-y",
                output_path
            ]

            process = await asyncio.create_subprocess_exec(
                *cmd_normalize,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            await process.communicate()

            return process.returncode == 0 and os.path.exists(output_path)

        except Exception:
            return False

    async def apply_fade(
        self,
        input_path: str,
        output_path: str,
        fade_in: float = 0,
        fade_out: float = 0
    ) -> bool:
        """
        Apply fade in/out effects

        Args:
            input_path: Input audio file path
            output_path: Output audio file path
            fade_in: Fade in duration in seconds
            fade_out: Fade out duration in seconds

        Returns:
            True if fade applied successfully, False otherwise
        """
        if not os.path.exists(input_path):
            return False

        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            # Get audio duration for fade out
            info = await self.get_audio_info(input_path)
            if not info:
                return False

            duration = info['duration']

            # Build filter
            filters = []
            if fade_in > 0:
                filters.append(f"afade=t=in:st=0:d={fade_in}")
            if fade_out > 0:
                fade_start = max(0, duration - fade_out)
                filters.append(f"afade=t=out:st={fade_start}:d={fade_out}")

            if not filters:
                return False

            filter_str = ",".join(filters)

            cmd = [
                self.ffmpeg_path,
                "-i", input_path,
                "-af", filter_str,
                "-y",
                output_path
            ]

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            await process.communicate()

            return process.returncode == 0 and os.path.exists(output_path)

        except Exception:
            return False

    async def trim_audio(
        self,
        input_path: str,
        output_path: str,
        start: float = 0,
        duration: Optional[float] = None
    ) -> bool:
        """
        Trim audio file

        Args:
            input_path: Input audio file path
            output_path: Output audio file path
            start: Start time in seconds
            duration: Duration in seconds (None for end of file)

        Returns:
            True if trim successful, False otherwise
        """
        if not os.path.exists(input_path):
            return False

        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            cmd = [
                self.ffmpeg_path,
                "-i", input_path,
                "-ss", str(start)
            ]

            if duration:
                cmd.extend(["-t", str(duration)])

            cmd.extend(["-c", "copy", "-y", output_path])

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            await process.communicate()

            return process.returncode == 0 and os.path.exists(output_path)

        except Exception:
            return False

    async def change_speed(
        self,
        input_path: str,
        output_path: str,
        speed: float = 1.0,
        preserve_pitch: bool = True
    ) -> bool:
        """
        Change audio playback speed

        Args:
            input_path: Input audio file path
            output_path: Output audio file path
            speed: Speed multiplier (1.0 = normal, 1.5 = 1.5x faster)
            preserve_pitch: Whether to preserve pitch when changing speed

        Returns:
            True if speed change successful, False otherwise
        """
        if not os.path.exists(input_path):
            return False

        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            if preserve_pitch:
                # Use atempo filter (supports 0.5 to 2.0)
                if speed < 0.5 or speed > 2.0:
                    # Chain multiple atempo filters for larger ranges
                    filters = []
                    remaining = speed
                    while remaining > 2.0:
                        filters.append("atempo=2.0")
                        remaining /= 2.0
                    while remaining < 0.5:
                        filters.append("atempo=0.5")
                        remaining /= 0.5
                    if remaining != 1.0:
                        filters.append(f"atempo={remaining}")
                    filter_str = ",".join(filters)
                else:
                    filter_str = f"atempo={speed}"
            else:
                # Use asetrate + atempo for pitch shift
                filter_str = f"asetrate=48000*{speed},aresample=48000"

            cmd = [
                self.ffmpeg_path,
                "-i", input_path,
                "-af", filter_str,
                "-y",
                output_path
            ]

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            await process.communicate()

            return process.returncode == 0 and os.path.exists(output_path)

        except Exception:
            return False

    async def merge_audio(
        self,
        input_paths: list,
        output_path: str,
        crossfade: float = 0
    ) -> bool:
        """
        Merge multiple audio files

        Args:
            input_paths: List of input audio file paths
            output_path: Output audio file path
            crossfade: Crossfade duration in seconds between tracks

        Returns:
            True if merge successful, False otherwise
        """
        if not input_paths or not all(os.path.exists(p) for p in input_paths):
            return False

        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

            if len(input_paths) == 1:
                # Just copy the file
                import shutil
                shutil.copy2(input_paths[0], output_path)
                return True

            # Build concat command
            if crossfade > 0:
                # Complex filter for crossfade
                # This is simplified - full implementation would be more complex
                pass

            # Simple concatenation
            cmd = [self.ffmpeg_path]
            for path in input_paths:
                cmd.extend(["-i", path])

            cmd.extend([
                "-filter_complex",
                f"concat=n={len(input_paths)}:v=0:a=1[out]",
                "-map", "[out]",
                "-y",
                output_path
            ])

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            await process.communicate()

            return process.returncode == 0 and os.path.exists(output_path)

        except Exception:
            return False

    async def extract_segment(
        self,
        input_path: str,
        output_path: str,
        start_time: float,
        end_time: float
    ) -> bool:
        """
        Extract a segment from audio file

        Args:
            input_path: Input audio file path
            output_path: Output audio file path
            start_time: Start time in seconds
            end_time: End time in seconds

        Returns:
            True if extraction successful, False otherwise
        """
        duration = end_time - start_time
        return await self.trim_audio(input_path, output_path, start_time, duration)

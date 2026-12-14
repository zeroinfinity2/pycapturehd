"""Unofficial CAPTURE-HD-PRO client."""
from .client import CaptureHD, CommandResult, Event
from .models import (Mode, VideoInput, CameraInput, AudioInput, RecordingFormat,
                     StreamingFormat, FileType, H264Profile, Snapshot, AudioState,
                     AudioChannel, StorageState)
from .exceptions import CaptureHDError, ConnectionLost, NotReady, InvalidState, CommandUncertain
__version__ = '0.1.2'  # single source; pyproject.toml reads it

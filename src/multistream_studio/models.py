from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field


class SourceType(str, Enum):
    camera = "camera"
    media = "media"
    browser = "browser"
    text = "text"


class VideoEncoder(str, Enum):
    nvenc = "h264_nvenc"
    qsv = "h264_qsv"
    vaapi = "h264_vaapi"
    x264 = "libx264"


class OutputPlatform(str, Enum):
    twitch = "twitch"
    youtube = "youtube"
    custom = "custom"


class SourceEffect(BaseModel):
    chroma_key: str | None = Field(
        default=None,
        description="Hex color for chroma key in format 0xRRGGBB, for example 0x00FF00",
    )
    opacity: float = Field(default=1.0, ge=0.0, le=1.0)


class Source(BaseModel):
    id: str
    type: SourceType
    input: str = Field(description="Path, device, or URL")
    x: int = 0
    y: int = 0
    width: int | None = None
    height: int | None = None
    text: str | None = None
    effects: SourceEffect = Field(default_factory=SourceEffect)


class AudioSettings(BaseModel):
    sample_rate: int = 48000
    channels: int = 2
    bitrate_kbps: int = 192
    gain_db: float = 0.0
    noise_suppression: bool = False
    vst_filters: list[str] = Field(
        default_factory=list,
        description="Arbitrary ffmpeg audio filters or plugin wrappers",
    )


class OutputProfile(BaseModel):
    id: str
    platform: OutputPlatform
    url: str
    stream_key: str
    bitrate_kbps: int = 6000
    maxrate_kbps: int = 6500
    bufsize_kbps: int = 12000
    gop: int = 120
    additional_filters: list[str] = Field(default_factory=list)


class RecordingSettings(BaseModel):
    enabled: bool = True
    path: str = "./recordings/session_%Y%m%d_%H%M%S.mkv"


class ProjectConfig(BaseModel):
    title: str = "New Live Session"
    width: int = 1920
    height: int = 1080
    fps: int = 60
    encoder: VideoEncoder = VideoEncoder.nvenc
    sources: list[Source] = Field(default_factory=list)
    audio: AudioSettings = Field(default_factory=AudioSettings)
    outputs: list[OutputProfile] = Field(default_factory=list)
    recording: RecordingSettings = Field(default_factory=RecordingSettings)
    browser_extensions: list[str] = Field(
        default_factory=list,
        description="Enabled helper browser widgets/extensions",
    )

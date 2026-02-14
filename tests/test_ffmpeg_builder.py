from multistream_studio.ffmpeg_builder import build_ffmpeg_command
from multistream_studio.models import OutputPlatform, OutputProfile, ProjectConfig, Source, SourceType


def test_build_command_contains_required_capabilities() -> None:
    config = ProjectConfig(
        sources=[
            Source(id="cam", type=SourceType.camera, input="/dev/video0", width=1920, height=1080),
            Source(id="txt", type=SourceType.text, input="generated", text="LIVE", x=10, y=10),
        ],
        outputs=[
            OutputProfile(
                id="twitch-main",
                platform=OutputPlatform.twitch,
                url="rtmp://live.twitch.tv/app",
                stream_key="abc",
                additional_filters=["eq=contrast=1.05"],
            ),
            OutputProfile(
                id="youtube-main",
                platform=OutputPlatform.youtube,
                url="rtmp://a.rtmp.youtube.com/live2",
                stream_key="xyz",
            ),
        ],
    )

    command = build_ffmpeg_command(config)
    assert "chromakey" not in command
    assert "drawtext" in command
    assert "h264_nvenc" in command
    assert "rtmp://live.twitch.tv/app/abc" in command
    assert "rtmp://a.rtmp.youtube.com/live2/xyz" in command
    assert "preview_8090.m3u8" in command
    assert "recordings/session_" in command

from __future__ import annotations

from shlex import quote

from .models import ProjectConfig, Source, SourceType


def _source_input_args(source: Source) -> list[str]:
    if source.type == SourceType.camera:
        return ["-f", "v4l2", "-i", source.input]
    if source.type == SourceType.text:
        return ["-f", "lavfi", "-i", "color=c=black:s=1920x1080:r=60"]
    return ["-i", source.input]


def _video_filter_for_source(source: Source, idx: int) -> str:
    chain: list[str] = []
    if source.width and source.height:
        chain.append(f"scale={source.width}:{source.height}")
    if source.effects.chroma_key:
        chain.append(f"chromakey={source.effects.chroma_key}:0.10:0.12")
    if source.effects.opacity < 1.0:
        chain.append(f"format=rgba,colorchannelmixer=aa={source.effects.opacity:.2f}")
    if source.type == SourceType.text and source.text:
        safe = source.text.replace(':', '\\:').replace("'", "\\'")
        chain.append(
            "drawtext="
            f"text='{safe}':x={source.x}:y={source.y}:fontsize=48:fontcolor=white:borderw=2"
        )

    expr = ",".join(chain) if chain else "null"
    return f"[{idx}:v]{expr}[v{idx}]"


def build_ffmpeg_command(config: ProjectConfig, preview_port: int = 8090) -> str:
    args = ["ffmpeg", "-y", "-hwaccel", "auto"]
    for source in config.sources:
        args.extend(_source_input_args(source))

    stream_count = len(config.outputs) + 2  # preview + recording
    filter_blocks = [_video_filter_for_source(src, idx) for idx, src in enumerate(config.sources)]

    if config.sources:
        current = "[v0]"
        for idx, source in enumerate(config.sources[1:], start=1):
            mix = f"[mix{idx}]"
            filter_blocks.append(f"{current}[v{idx}]overlay={source.x}:{source.y}:format=auto{mix}")
            current = mix
        filter_blocks.append(f"{current}split={stream_count}" + "".join(f"[out{i}]" for i in range(stream_count)))
    else:
        args.extend(["-f", "lavfi", "-i", f"color=c=black:s={config.width}x{config.height}:r={config.fps}"])
        filter_blocks.append(f"[0:v]split={stream_count}" + "".join(f"[out{i}]" for i in range(stream_count)))

    output_labels: dict[int, str] = {i: f"[out{i}]" for i in range(stream_count)}
    for idx, output in enumerate(config.outputs, start=1):
        if output.additional_filters:
            processed = f"[stream{idx}]"
            filter_blocks.append(f"{output_labels[idx]}{','.join(output.additional_filters)}{processed}")
            output_labels[idx] = processed

    audio_chain = [f"aformat=sample_rates={config.audio.sample_rate}:channel_layouts=stereo"]
    if config.audio.gain_db:
        audio_chain.append(f"volume={config.audio.gain_db}dB")
    if config.audio.noise_suppression:
        audio_chain.append("afftdn")
    audio_chain.extend(config.audio.vst_filters)

    args.extend(["-filter_complex", ";".join(filter_blocks)])
    args.extend(
        [
            "-c:v",
            config.encoder.value,
            "-pix_fmt",
            "yuv420p",
            "-r",
            str(config.fps),
            "-g",
            "120",
            "-c:a",
            "aac",
            "-b:a",
            f"{config.audio.bitrate_kbps}k",
            "-af",
            ",".join(audio_chain),
        ]
    )

    for idx, output in enumerate(config.outputs, start=1):
        args.extend(
            [
                "-map",
                output_labels[idx],
                "-map",
                "0:a?",
                "-b:v",
                f"{output.bitrate_kbps}k",
                "-maxrate",
                f"{output.maxrate_kbps}k",
                "-bufsize",
                f"{output.bufsize_kbps}k",
                "-f",
                "flv",
                f"{output.url}/{output.stream_key}",
            ]
        )

    preview_label = output_labels[0]
    args.extend(
        [
            "-map",
            preview_label,
            "-map",
            "0:a?",
            "-f",
            "hls",
            "-hls_time",
            "1",
            "-hls_list_size",
            "3",
            f"preview_{preview_port}.m3u8",
        ]
    )

    if config.recording.enabled:
        args.extend(["-map", output_labels[stream_count - 1], "-map", "0:a?", "-f", "matroska", config.recording.path])

    return " ".join(quote(part) for part in args)



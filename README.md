# Multistream Studio

Прототип серверного приложения для одновременного прямого эфира на несколько платформ (например, Twitch + YouTube) с отдельной обработкой видео-потока на каждый выход.

## Что реализовано

- **Мультистрим**: несколько RTMP-выходов в одном профиле.
- **Раздельная пост-обработка по выходам**: `additional_filters` для каждого выхода (например, отдельный LUT/контраст/резкость).
- **Видеоускорение**: выбор кодека `h264_nvenc`, `h264_qsv`, `h264_vaapi`, `libx264`.
- **Аудионастройка**: sample rate, bitrate, gain, шумоподавление, цепочка VST/FFmpeg фильтров.
- **Запись эфира**: локальная запись в Matroska (`.mkv`).
- **Предпросмотр**: генерация HLS предпросмотра (`preview_8090.m3u8`).
- **Источники и эффекты**:
  - camera/media/browser/text;
  - хромакей (`chromakey`), прозрачность, наложение текста (`drawtext`);
  - браузерные добавки/виджеты задаются списком `browser_extensions` и источниками типа `browser`.

## Быстрый старт

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
uvicorn multistream_studio.app:app --reload --app-dir src
```

## API

- `GET /health`
- `GET /config`
- `PUT /config`
- `POST /preview-command` — получить собранную FFmpeg-команду
- `POST /start` — запуск FFmpeg
- `POST /stop` — остановка
- `GET /status`

## Пример payload для `/config`

```json
{
  "title": "Gaming stream",
  "width": 1920,
  "height": 1080,
  "fps": 60,
  "encoder": "h264_nvenc",
  "sources": [
    {"id": "cam", "type": "camera", "input": "/dev/video0", "width": 1920, "height": 1080},
    {"id": "overlay", "type": "browser", "input": "https://example.com/overlay", "x": 1300, "y": 20, "width": 600, "height": 300},
    {"id": "title", "type": "text", "input": "generated", "text": "LIVE", "x": 40, "y": 40}
  ],
  "audio": {
    "sample_rate": 48000,
    "channels": 2,
    "bitrate_kbps": 192,
    "gain_db": 2.5,
    "noise_suppression": true,
    "vst_filters": ["acompressor=threshold=-20dB:ratio=2"]
  },
  "outputs": [
    {
      "id": "tw",
      "platform": "twitch",
      "url": "rtmp://live.twitch.tv/app",
      "stream_key": "TWITCH_KEY",
      "additional_filters": ["eq=contrast=1.08:saturation=1.1"]
    },
    {
      "id": "yt",
      "platform": "youtube",
      "url": "rtmp://a.rtmp.youtube.com/live2",
      "stream_key": "YOUTUBE_KEY",
      "additional_filters": ["unsharp=5:5:0.8:3:3:0.4"]
    }
  ],
  "recording": {"enabled": true, "path": "./recordings/live_%Y%m%d_%H%M%S.mkv"},
  "browser_extensions": ["alerts", "chat-overlay"]
}
```

## Примечания

- Для реального продакшена стоит добавить очереди задач, отдельный воркер запуска FFmpeg, лог-стриминг и валидацию доступности устройств/URL.
- VST обычно используется через внешние хосты/bridge, но в данной модели можно передавать совместимую цепочку аудио-фильтров FFmpeg в `vst_filters`.

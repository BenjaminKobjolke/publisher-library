"""Fixed values that are the same for every publisher; the limits of a platform belong to its publisher."""

MEDIA_MIMETYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".mp4": "video/mp4"}
VIDEO_KIND = "video"
# Windows creates these by itself.
IGNORED_FILES = {"thumbs.db", "desktop.ini"}

PROGRESS_SECONDS = 10
CAPTION_PREVIEW_CHARS = 40

AUDIO_BITRATE_BPS = 128_000
MIN_VIDEO_BITRATE_BPS = 300_000
# The rest is kept for the container and for inaccurate bitrates.
VIDEO_SIZE_FACTOR = 0.9

from __future__ import annotations

import hashlib
import math
from datetime import datetime
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from vcme.backends.base import GenerationBackend
from vcme.schema import VCURequest, VCUResult


WIDTH = 768
HEIGHT = 432
FPS = 16
SECONDS = 4
FRAME_COUNT = FPS * SECONDS


class DemoVideoBackend(GenerationBackend):
    name = "demo_video"

    def generate(self, request: VCURequest, output_dir: Path) -> VCUResult:
        output_dir.mkdir(parents=True, exist_ok=True)
        output = output_dir / f"{request.task_id}-demo.mp4"

        try:
            frames = _make_frames(request)
            _write_video(output, frames)
            status = "completed"
            error = None
        except Exception as exc:  # pragma: no cover - surfaced in UI for demo safety
            status = "failed"
            error = str(exc)

        return VCUResult(
            **request.model_dump(),
            status=status,
            output=str(output) if output.exists() else None,
            error=error,
            completed_at=datetime.utcnow(),
        )


def _make_frames(request: VCURequest) -> list[np.ndarray]:
    if request.footage is None:
        return _text_to_video_frames(request.text, request.mode)

    source = Path(request.footage.path)
    if request.footage.type == "image":
        image = Image.open(source).convert("RGB")
        return _image_to_video_frames(image, request.text, request.mode)

    return _video_to_video_frames(source, request.text, request.mode)


def _write_video(path: Path, frames: list[np.ndarray]) -> None:
    with imageio.get_writer(
        path,
        fps=FPS,
        codec="libx264",
        quality=8,
        macro_block_size=16,
    ) as writer:
        for frame in frames:
            writer.append_data(frame)


def _text_to_video_frames(prompt: str, mode: str) -> list[np.ndarray]:
    seed = int(hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:8], 16)
    color_a = np.array([(seed >> 0) & 255, (seed >> 8) & 255, (seed >> 16) & 255])
    color_b = np.array([(seed >> 5) & 255, (seed >> 13) & 255, (seed >> 21) & 255])
    color_a = (color_a * 0.55 + np.array([30, 38, 48]) * 0.45).astype(np.uint8)
    color_b = (color_b * 0.65 + np.array([30, 90, 110]) * 0.35).astype(np.uint8)

    yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH]
    frames: list[np.ndarray] = []

    for index in range(FRAME_COUNT):
        t = index / max(FRAME_COUNT - 1, 1)
        wave = (np.sin((xx / 48) + (yy / 64) + t * math.tau * 2) + 1) / 2
        radial = np.sqrt((xx - WIDTH * (0.35 + 0.2 * t)) ** 2 + (yy - HEIGHT * 0.45) ** 2)
        radial = np.clip(1 - radial / 520, 0, 1)
        mix = np.clip(wave * 0.55 + radial * 0.65, 0, 1)
        frame = (color_a * (1 - mix[..., None]) + color_b * mix[..., None]).astype(np.uint8)
        image = Image.fromarray(frame, "RGB")
        image = _add_motion_marks(image, index, prompt)
        image = _add_prompt_panel(image, "TEXT TO VIDEO", prompt, mode)
        frames.append(np.asarray(image))

    return frames


def _image_to_video_frames(source: Image.Image, prompt: str, mode: str) -> list[np.ndarray]:
    source = _fit_cover(source, WIDTH, HEIGHT)
    frames: list[np.ndarray] = []

    for index in range(FRAME_COUNT):
        t = index / max(FRAME_COUNT - 1, 1)
        zoom = 1.0 + 0.09 * t
        crop_w = int(WIDTH / zoom)
        crop_h = int(HEIGHT / zoom)
        offset_x = int((WIDTH - crop_w) * (0.5 + 0.15 * math.sin(t * math.tau)))
        offset_y = int((HEIGHT - crop_h) * (0.5 + 0.12 * math.cos(t * math.tau)))
        crop = source.crop((offset_x, offset_y, offset_x + crop_w, offset_y + crop_h))
        image = crop.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
        image = _stylize(image, prompt, strength=0.58)
        image = _add_prompt_panel(image, "IMAGE TO VIDEO", prompt, mode)
        frames.append(np.asarray(image))

    return frames


def _video_to_video_frames(source: Path, prompt: str, mode: str) -> list[np.ndarray]:
    reader = imageio.get_reader(source)
    raw_frames: list[Image.Image] = []

    try:
        for index, frame in enumerate(reader):
            if index % 2 == 0:
                raw_frames.append(_fit_cover(Image.fromarray(frame).convert("RGB"), WIDTH, HEIGHT))
            if len(raw_frames) >= FRAME_COUNT:
                break
    finally:
        reader.close()

    if not raw_frames:
        raise ValueError("Could not read any frames from the input video.")

    frames: list[np.ndarray] = []
    for index in range(FRAME_COUNT):
        image = raw_frames[index % len(raw_frames)]
        image = _stylize(image, prompt, strength=0.7)
        image = _add_motion_marks(image, index, prompt)
        image = _add_prompt_panel(image, "VIDEO TO VIDEO", prompt, mode)
        frames.append(np.asarray(image))

    return frames


def _fit_cover(image: Image.Image, width: int, height: int) -> Image.Image:
    return ImageOps.fit(image, (width, height), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))


def _stylize(image: Image.Image, prompt: str, strength: float) -> Image.Image:
    words = prompt.lower()
    edited = image.filter(ImageFilter.SMOOTH_MORE)

    if any(word in words for word in ("anime", "cartoon", "comic")):
        edited = ImageOps.posterize(edited, 4)
        edited = ImageEnhance.Color(edited).enhance(1.45)
        edited = ImageEnhance.Contrast(edited).enhance(1.18)
    elif any(word in words for word in ("cyberpunk", "neon", "future", "futuristic")):
        base = np.asarray(edited).astype(np.float32)
        tint = np.zeros_like(base)
        tint[..., 0] = 80
        tint[..., 1] = 18
        tint[..., 2] = 115
        glow = base * 0.82 + tint * 0.55
        glow[..., 1] += np.maximum(base[..., 2] - base[..., 0], 0) * 0.35
        edited = Image.fromarray(np.clip(glow, 0, 255).astype(np.uint8), "RGB")
        edited = ImageEnhance.Contrast(edited).enhance(1.22)
    elif any(word in words for word in ("snow", "winter", "ice")):
        edited = ImageEnhance.Color(edited).enhance(0.72)
        overlay = Image.new("RGB", edited.size, (205, 220, 235))
        edited = Image.blend(edited, overlay, 0.2)
    elif any(word in words for word in ("rain", "rainy", "storm")):
        edited = ImageEnhance.Brightness(edited).enhance(0.82)
        edited = ImageEnhance.Contrast(edited).enhance(1.25)
    else:
        edited = ImageEnhance.Color(edited).enhance(1.2)
        edited = ImageEnhance.Contrast(edited).enhance(1.12)

    return Image.blend(image, edited, strength)


def _add_motion_marks(image: Image.Image, index: int, prompt: str) -> Image.Image:
    draw = ImageDraw.Draw(image, "RGBA")
    words = prompt.lower()

    if any(word in words for word in ("rain", "rainy", "storm", "cyberpunk", "neon")):
        for line_index in range(0, 24):
            x = (line_index * 43 + index * 9) % (WIDTH + 120) - 80
            y = (line_index * 29 + index * 13) % (HEIGHT + 80) - 40
            draw.line((x, y, x + 34, y + 72), fill=(210, 230, 255, 70), width=2)

    if any(word in words for word in ("snow", "winter", "ice")):
        for dot_index in range(0, 70):
            x = (dot_index * 71 + index * 3) % WIDTH
            y = (dot_index * 37 + index * 6) % HEIGHT
            draw.ellipse((x, y, x + 2, y + 2), fill=(245, 250, 255, 150))

    return image


def _add_prompt_panel(image: Image.Image, label: str, prompt: str, mode: str) -> Image.Image:
    draw = ImageDraw.Draw(image, "RGBA")
    panel_h = 104
    draw.rectangle((0, HEIGHT - panel_h, WIDTH, HEIGHT), fill=(8, 12, 18, 190))
    draw.rectangle((0, 0, WIDTH, 40), fill=(8, 12, 18, 150))

    draw.text((22, 12), f"VCU-lite demo | {label}", fill=(235, 242, 250, 255))
    draw.text((22, HEIGHT - panel_h + 18), f"T: {_clip(prompt, 84)}", fill=(255, 255, 255, 255))
    draw.text((22, HEIGHT - panel_h + 46), f"F: source footage | M: none | mode: {mode}", fill=(198, 218, 232, 255))
    draw.text((22, HEIGHT - panel_h + 72), "Demo backend output. Replace backend with Replicate/VACE for real generation.", fill=(160, 176, 190, 255))
    return image


def _clip(text: str, max_chars: int) -> str:
    text = " ".join(text.split())
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."

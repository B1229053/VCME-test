from __future__ import annotations

import os
import shutil
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import requests
from gradio_client import Client, handle_file
import imageio.v2 as imageio
from PIL import Image

from vcme.backends.base import GenerationBackend
from vcme.schema import FootageInput, VCURequest, VCUResult


DEFAULT_NEGATIVE_PROMPT = (
    "Bright tones, overexposed, static, blurred details, subtitles, style, works, "
    "paintings, images, static, overall gray, worst quality, low quality, JPEG "
    "compression residue, ugly, incomplete, extra fingers, poorly drawn hands, "
    "poorly drawn faces, deformed, disfigured, misshapen limbs, fused fingers, "
    "still picture, messy background, three legs, many people in the background, "
    "walking backwards, watermark, text, signature"
)


class HuggingFaceSpaceBackend(GenerationBackend):
    name = "hf_space"

    def generate(self, request: VCURequest, output_dir: Path) -> VCUResult:
        output_dir.mkdir(parents=True, exist_ok=True)

        try:
            if request.mode == "text_to_video":
                output, generator_name, generator_url = _run_wan_official_t2v(request, output_dir)
            elif request.mode == "image_to_video":
                output, generator_name, generator_url = _run_wan_fast_i2v(request, output_dir)
            else:
                output, generator_name, generator_url = _run_vace_fast_gallery(request, output_dir)

            return VCUResult(
                **request.model_dump(),
                status="completed",
                output=str(output),
                external_generator=generator_name,
                external_generator_url=generator_url,
                completed_at=datetime.utcnow(),
            )
        except Exception as exc:  # pragma: no cover - shown in Streamlit UI
            return VCUResult(
                **request.model_dump(),
                status="failed",
                error=(
                    f"{exc}. Free Hugging Face Spaces can be queued, asleep, or rate-limited. "
                    "Try again later or use Backend = external_ai for the manual import workflow."
                ),
                completed_at=datetime.utcnow(),
            )


def _client(space_id: str) -> Client:
    token = os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_TOKEN") or None
    return Client(space_id, token=token)


def _run_wan_official_t2v(request: VCURequest, output_dir: Path) -> tuple[Path, str, str]:
    space_id = "Wan-AI/Wan2.1"
    client = _client(space_id)
    size = os.getenv("HF_WAN_T2V_SIZE", "1280*720")
    watermark = os.getenv("HF_WAN_WATERMARK", "true").lower() == "true"
    seed = float(os.getenv("HF_WAN_SEED", "-1"))

    client.predict(
        request.text,
        size,
        watermark,
        seed,
        api_name="/t2v_generation_async",
    )

    output = _poll_wan_official_status(client)
    return _save_video_output(output, output_dir, request.task_id, "hf-wan-t2v"), space_id, "https://huggingface.co/spaces/Wan-AI/Wan2.1"


def _poll_wan_official_status(client: Client) -> Any:
    timeout_seconds = int(os.getenv("HF_SPACE_TIMEOUT_SECONDS", "900"))
    interval_seconds = int(os.getenv("HF_SPACE_POLL_INTERVAL_SECONDS", "15"))
    deadline = time.time() + timeout_seconds
    last_state: Any = None

    while time.time() < deadline:
        status = client.predict(api_name="/status_refresh")
        last_state = status
        video = status[0] if isinstance(status, (tuple, list)) and status else None
        if _has_video(video):
            return video
        time.sleep(interval_seconds)

    raise TimeoutError(f"Timed out waiting for Wan2.1 output. Last status: {last_state!r}")


def _run_wan_fast_i2v(request: VCURequest, output_dir: Path) -> tuple[Path, str, str]:
    if request.footage is None or request.footage.type != "image":
        raise ValueError("image_to_video needs an uploaded image for the Hugging Face Space backend")

    space_id = "multimodalart/wan2-1-fast"
    client = _client(space_id)
    output = client.predict(
        handle_file(request.footage.path),
        request.text,
        float(os.getenv("HF_WAN_HEIGHT", "512")),
        float(os.getenv("HF_WAN_WIDTH", "896")),
        os.getenv("HF_NEGATIVE_PROMPT", DEFAULT_NEGATIVE_PROMPT),
        float(os.getenv("HF_DURATION_SECONDS", "2")),
        float(os.getenv("HF_GUIDANCE_SCALE", "1")),
        float(os.getenv("HF_STEPS", "4")),
        float(os.getenv("HF_WAN_SEED", "42")),
        os.getenv("HF_RANDOMIZE_SEED", "true").lower() == "true",
        api_name="/generate_video",
    )
    return _save_video_output(output, output_dir, request.task_id, "hf-wan-fast"), space_id, "https://huggingface.co/spaces/multimodalart/wan2-1-fast"


def _run_vace_fast_gallery(request: VCURequest, output_dir: Path) -> tuple[Path, str, str]:
    if request.footage is None:
        raise ValueError("video_to_video needs an uploaded source video for the VACE Space backend")

    space_id = "linoyts/wan2-1-VACE-fast"
    client = _client(space_id)
    gallery_item = _gallery_item(request.footage.path, request.footage.type)

    try:
        output = client.predict(
            [gallery_item],
            os.getenv("HF_VACE_MODE", "Reference"),
            request.text,
            float(os.getenv("HF_WAN_HEIGHT", "512")),
            float(os.getenv("HF_WAN_WIDTH", "896")),
            os.getenv("HF_NEGATIVE_PROMPT", DEFAULT_NEGATIVE_PROMPT),
            float(os.getenv("HF_DURATION_SECONDS", "2.3")),
            float(os.getenv("HF_GUIDANCE_SCALE", "1")),
            float(os.getenv("HF_STEPS", "6")),
            float(os.getenv("HF_WAN_SEED", "1")),
            os.getenv("HF_RANDOMIZE_SEED", "true").lower() == "true",
            os.getenv("HF_REMOVE_BACKGROUND", "false").lower() == "true",
            api_name="/generate_video",
        )
        return _save_video_output(output, output_dir, request.task_id, "hf-vace-fast"), space_id, "https://huggingface.co/spaces/linoyts/wan2-1-VACE-fast"
    except Exception:
        fallback_image = _extract_first_frame(request.footage.path, output_dir, request.task_id)
        fallback_request = request.model_copy(
            update={
                "mode": "image_to_video",
                "footage": FootageInput(type="image", path=str(fallback_image)),
            }
        )
        output, fallback_space, fallback_url = _run_wan_fast_i2v(fallback_request, output_dir)
        return output, f"{space_id} fallback via {fallback_space}", fallback_url


def _gallery_item(path: str, media_type: str) -> dict[str, Any]:
    if media_type == "video":
        return {"video": handle_file(path), "caption": None}
    return {"image": handle_file(path), "caption": None}


def _extract_first_frame(video_path: str, output_dir: Path, task_id: str) -> Path:
    reader = imageio.get_reader(video_path)
    try:
        frame = reader.get_data(0)
    finally:
        reader.close()

    target = output_dir / f"{task_id}-source-frame.png"
    Image.fromarray(frame).convert("RGB").save(target)
    return target


def _has_video(value: Any) -> bool:
    return _extract_video_path_or_url(value) is not None


def _save_video_output(output: Any, output_dir: Path, task_id: str, suffix: str) -> Path:
    source = _extract_video_path_or_url(output)
    if source is None:
        raise ValueError(f"Hugging Face Space returned no video output: {output!r}")

    target = output_dir / f"{task_id}-{suffix}.mp4"

    if source.startswith("http://") or source.startswith("https://"):
        response = requests.get(source, timeout=300)
        response.raise_for_status()
        target.write_bytes(response.content)
        return target

    source_path = Path(source)
    if not source_path.exists():
        raise FileNotFoundError(f"Generated video path does not exist: {source_path}")

    shutil.copy2(source_path, target)
    return target


def _extract_video_path_or_url(output: Any) -> str | None:
    if isinstance(output, str):
        return output

    if isinstance(output, dict):
        if isinstance(output.get("video"), str):
            return output["video"]
        if isinstance(output.get("path"), str):
            return output["path"]
        for value in output.values():
            found = _extract_video_path_or_url(value)
            if found:
                return found

    if isinstance(output, (list, tuple)):
        for item in output:
            found = _extract_video_path_or_url(item)
            if found:
                return found

    return None

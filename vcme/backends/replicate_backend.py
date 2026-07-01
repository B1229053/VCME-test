from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

import replicate
import requests

from vcme.backends.base import GenerationBackend
from vcme.schema import VCURequest, VCUResult


class ReplicateBackend(GenerationBackend):
    name = "replicate"

    def generate(self, request: VCURequest, output_dir: Path) -> VCUResult:
        token = os.getenv("REPLICATE_API_TOKEN")
        if not token:
            return VCUResult(
                **request.model_dump(),
                status="failed",
                error="REPLICATE_API_TOKEN is not set. Use the mock backend or configure .env.",
                completed_at=datetime.utcnow(),
            )

        model = os.getenv("REPLICATE_MODEL", "").strip()
        if not model:
            return _failed(request, "REPLICATE_MODEL is not set. Add a model id to .env.")

        output_dir.mkdir(parents=True, exist_ok=True)

        try:
            input_payload = _build_input_payload(request)
            output = replicate.run(model, input=input_payload, use_file_output=False)
            output_url = _pick_output_url(output)
            if not output_url:
                return _failed(request, f"Replicate returned no downloadable output: {output!r}")

            target = output_dir / f"{request.task_id}-replicate.mp4"
            download_file(output_url, target)
            return VCUResult(
                **request.model_dump(),
                status="completed",
                output=str(target),
                completed_at=datetime.utcnow(),
            )
        except Exception as exc:  # pragma: no cover - surfaced in UI
            return _failed(request, str(exc))


def _build_input_payload(request: VCURequest) -> dict[str, object]:
    prompt_field = os.getenv("REPLICATE_PROMPT_FIELD", "prompt")
    video_field = os.getenv("REPLICATE_VIDEO_FIELD", "video")
    image_field = os.getenv("REPLICATE_IMAGE_FIELD", "image")
    extra_json = os.getenv("REPLICATE_EXTRA_INPUT_JSON", "{}")

    payload: dict[str, object] = {prompt_field: request.text}

    if request.footage is not None:
        media_field = image_field if request.footage.type == "image" else video_field
        payload[media_field] = Path(request.footage.path)

    if request.mask is not None:
        payload["mask"] = Path(request.mask.path)

    if extra_json.strip():
        payload.update(json.loads(extra_json))

    return payload


def _pick_output_url(output: object) -> str | None:
    if isinstance(output, str):
        return output

    if isinstance(output, dict):
        for key in ("video", "output", "url"):
            value = output.get(key)
            if isinstance(value, str):
                return value
            if isinstance(value, list):
                picked = _pick_output_url(value)
                if picked:
                    return picked

    if isinstance(output, list):
        for item in output:
            picked = _pick_output_url(item)
            if picked:
                return picked

    return None


def _failed(request: VCURequest, error: str) -> VCUResult:
    return VCUResult(
        **request.model_dump(),
        status="failed",
        error=error,
        completed_at=datetime.utcnow(),
    )


def download_file(url: str, target: Path) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    response = requests.get(url, timeout=120)
    response.raise_for_status()
    target.write_bytes(response.content)
    return target

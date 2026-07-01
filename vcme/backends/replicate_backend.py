from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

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

        return VCUResult(
            **request.model_dump(),
            status="failed",
            error=(
                "Replicate backend is configured but no concrete model adapter has been "
                "selected yet. Add the chosen model endpoint in replicate_backend.py."
            ),
            completed_at=datetime.utcnow(),
        )


def download_file(url: str, target: Path) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    response = requests.get(url, timeout=120)
    response.raise_for_status()
    target.write_bytes(response.content)
    return target


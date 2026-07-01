from __future__ import annotations

from datetime import datetime
from pathlib import Path

from vcme.backends.base import GenerationBackend
from vcme.schema import VCURequest, VCUResult
from vcme.storage import copy_media


class MockBackend(GenerationBackend):
    name = "mock"

    def generate(self, request: VCURequest, output_dir: Path) -> VCUResult:
        output = None
        error = None

        if request.footage is not None:
            output = str(copy_media(request.footage.path, output_dir, request.task_id))
        else:
            output_dir.mkdir(parents=True, exist_ok=True)
            placeholder = output_dir / f"{request.task_id}-mock.txt"
            placeholder.write_text(
                "Mock text-to-video output.\n\n"
                f"Prompt: {request.text}\n",
                encoding="utf-8",
            )
            output = str(placeholder)

        return VCUResult(
            **request.model_dump(),
            status="completed",
            output=output,
            error=error,
            completed_at=datetime.utcnow(),
        )


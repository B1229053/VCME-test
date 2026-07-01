from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from vcme.schema import VCURequest, VCUResult


class GenerationBackend(ABC):
    name: str

    @abstractmethod
    def generate(self, request: VCURequest, output_dir: Path) -> VCUResult:
        """Generate output media from a VCU-lite request."""


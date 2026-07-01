from __future__ import annotations

from vcme.backends.base import GenerationBackend
from vcme.backends.mock_backend import MockBackend
from vcme.backends.replicate_backend import ReplicateBackend


def get_backend(name: str) -> GenerationBackend:
    if name == "mock":
        return MockBackend()
    if name == "replicate":
        return ReplicateBackend()
    raise ValueError(f"Unknown backend: {name}")


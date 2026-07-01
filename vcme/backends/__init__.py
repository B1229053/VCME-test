from __future__ import annotations

from vcme.backends.base import GenerationBackend
from vcme.backends.demo_video_backend import DemoVideoBackend
from vcme.backends.huggingface_space_backend import HuggingFaceSpaceBackend
from vcme.backends.mock_backend import MockBackend
from vcme.backends.replicate_backend import ReplicateBackend


def get_backend(name: str) -> GenerationBackend:
    if name == "mock":
        return MockBackend()
    if name == "demo_video":
        return DemoVideoBackend()
    if name == "hf_space":
        return HuggingFaceSpaceBackend()
    if name == "replicate":
        return ReplicateBackend()
    raise ValueError(f"Unknown backend: {name}")

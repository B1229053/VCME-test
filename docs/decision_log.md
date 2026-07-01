# Decision Log

## 2026-07-01: Real Video Generation Demo Strategy

### Decision

For the first real AI video generation demo, VCME-test will use a free external generation workflow based on Hugging Face Wan/VACE Spaces as the main path.

The local app will stay responsible for:

- collecting the user's editing request
- converting it into VCU-lite `[T; F; M]`
- showing the structured VCU JSON
- attempting automated generation through Hugging Face Spaces
- importing the generated MP4 back into the app when using manual fallback
- saving the completed demo job record

The first automated integration will call free hosted Hugging Face Spaces through `gradio_client`. If the free Space is unavailable, the app keeps the manual external import workflow as a fallback.

For video-to-video, the app first attempts the VACE Fast Space. During implementation, that Space accepted API calls but raised an upstream app exception for video gallery input, so VCME now falls back to extracting the first frame and calling Wan2.1 Fast image-to-video. This is good enough for an automated AI video generation demo, but it is not a guaranteed precise local-edit method.

### Mask Decision

VCME now accepts optional mask files and stores them as `M` in VCU-lite. This lets the project demonstrate the correct data structure for local editing, even though the current free Hugging Face backends do not reliably perform true video mask inpainting. A future backend should consume this mask directly.

### Main Path

Use free Hugging Face Spaces related to Wan/VACE:

- Wan2.1 Space: https://huggingface.co/spaces/Wan-AI/Wan2.1
- Wan2.1 Fast Space: https://huggingface.co/spaces/multimodalart/wan2-1-fast
- Wan2.1 VACE Fast Space: https://huggingface.co/spaces/linoyts/wan2-1-VACE-fast

This path is preferred because:

- it is free to try
- it produces real AI-generated video
- it does not require this laptop to have NVIDIA CUDA
- it stays close to the VACE/Wan research direction used by the project team
- it can be explained as a replaceable generation backend for the same VCU-lite request

### Alternatives Considered

#### Replicate API

Replicate is easier to integrate directly into code, but it is not the main path because it usually requires paid credits or billing setup. It remains a future integration option.

#### Local VACE or Wan Inference

Local inference is not the main path because the current laptop does not have an NVIDIA CUDA GPU. The project can still use VACE's VCU concept without running the full VACE model locally.

#### Kling, PixVerse, Luma, Pika

These tools may provide free web credits and can be used as backup video sources. They are not the main path because they are less directly connected to the VACE/Wan research direction and are harder to integrate cleanly into the app workflow.

#### Current `demo_video` Backend

The `demo_video` backend is useful for rehearsing the UI and showing the VCU-lite workflow, but it is not real AI generation. It should be described honestly as a local presentation backend.

### Next Implementation Tasks

1. Add an `external_ai` workflow in the Streamlit app. Done.
2. Let the app display the VCU-lite request in a copy-friendly format. Done.
3. Show recommended free Hugging Face generator links based on the selected mode. Done.
4. Let the user upload the externally generated MP4 result. Done.
5. Save a completed job record that links the original input, prompt, VCU JSON, external generator, and imported output video. Done.
6. Keep `demo_video` as a fallback for presentation rehearsal. Done.

### Demo Wording

Use this wording when explaining the architecture:

```text
The system uses a VCU-lite format inspired by VACE: text condition, footage condition, and optional mask condition. For the first demo, VCME prepares and records this structured editing request, then routes the generation step to a free Wan/VACE Hugging Face Space. The generated MP4 is imported back into VCME for before/after viewing and job record storage.
```

Use this wording if the local `demo_video` backend is shown:

```text
This is a local presentation backend. It creates a real MP4 to validate the workflow, but it is not the AI model. The real generation path uses free external Wan/VACE Spaces.
```

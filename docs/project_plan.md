# VCME-test Project Plan

## Goal

Build a short-video AI editing demo inspired by VACE's Video Condition Unit.

The system abstracts editing requests into:

```text
VCU-lite = [T; F; M]
```

- `T`: text prompt
- `F`: source footage or reference image
- `M`: optional mask, reserved for local editing

## First Demo Scope

The first demo focuses on a short and reliable workflow:

1. Upload one image or 3-5 second video.
2. Choose `text_to_video`, `image_to_video`, or `video_to_video`.
3. Enter a prompt.
4. Convert the request into VCU-lite JSON.
5. Send it to a backend.
6. Show before/after output.
7. Save the job record for reproducibility.

## Why This Is Related to VACE

VACE proposes a unified way to represent different video creation and editing tasks using text, visual context, and masks. This project borrows that system design idea without requiring the local machine to run the full VACE model.

## Implementation Choices

- UI: Streamlit
- Language: Python
- Job format: Pydantic models
- Presentation backend: local `demo_video` backend that creates MP4 files
- Local test backend: mock backend
- Real backend: Replicate or cloud-hosted VACE/Wan adapter

## Milestones

### Milestone 1: Local Demo Shell

- Build upload UI
- Generate VCU-lite JSON
- Save jobs
- Use mock backend

### Milestone 2: Real Generation

- Choose a cloud video generation model
- Add API token through `.env`
- Download generated mp4 to `data/outputs`

### Milestone 3: Masked Editing

- Add mask upload
- Store mask in VCU JSON
- Route masked jobs to a backend that supports inpainting or masked video editing

## Risks

- Local machine does not have NVIDIA CUDA, so heavy video models should run in the cloud.
- Video generation APIs can be slow or unstable.
- Masked editing is more difficult than full-frame style transfer.

## Demo Success Criteria

- The user can complete one end-to-end editing flow.
- The app shows the VCU-lite representation.
- The app saves an output and a job record.
- The presentation can explain how this can later connect to VACE.

# VCME-test

VCME-test is a short-video editing demo inspired by VACE's Video Condition Unit idea.

The project turns a user editing request into a simple VCU-lite package:

```text
VCU-lite = [T; F; M]
```

- `T`: text prompt
- `F`: footage, such as an input image or short video
- `M`: mask, optional in the first demo

The first implementation focuses on a reliable demo workflow: upload media, write a prompt, produce a VCU JSON record, run a backend, and show a before/after result.

## Current Scope

- Streamlit demo app
- Image/video upload
- `text_to_video`, `image_to_video`, and `video_to_video` modes
- VCU-lite JSON preview and job records
- Local demo backend that creates a real MP4 for presentation flow
- Mock backend for app-flow testing
- Configurable Replicate backend for real video generation
- Planned external AI workflow using free Hugging Face Wan/VACE Spaces

See [docs/decision_log.md](docs/decision_log.md) for the current demo strategy and backend decision record.

## Quick Start

```powershell
cd VCME-test
uv sync
uv run streamlit run app.py
```

If `uv` is not available, install Python 3.12 and use:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Real Generation Backend

Copy `.env.example` to `.env` and add a Replicate API token:

```text
REPLICATE_API_TOKEN=your_token_here
VCME_DEFAULT_BACKEND=replicate
REPLICATE_MODEL=owner/model-or-owner/model:version
REPLICATE_PROMPT_FIELD=prompt
REPLICATE_VIDEO_FIELD=video
REPLICATE_IMAGE_FIELD=image
REPLICATE_EXTRA_INPUT_JSON={}
```

The Replicate backend is intentionally isolated in `vcme/backends/replicate_backend.py` so the model can be swapped without changing the UI or VCU format.

The local `demo_video` backend creates a real MP4 without a cloud API. Use it to rehearse the presentation and explain the VCU-lite flow, then switch to `replicate` when the model and token are ready.

## Demo Goal

For the first school demo, the target flow is:

1. Upload a 3-5 second clip or one image.
2. Enter an edit prompt.
3. Show the generated VCU-lite JSON.
4. Generate an output.
5. Show before/after media and save the job record.

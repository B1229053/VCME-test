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
- Optional mask upload for VCU-lite `M`
- `text_to_video`, `image_to_video`, and `video_to_video` modes
- VCU-lite JSON preview and job records
- Local demo backend that creates a real MP4 for presentation flow
- Mock backend for app-flow testing
- Configurable Replicate backend for real video generation
- Planned external AI workflow using free Hugging Face Wan/VACE Spaces
- Automated Hugging Face Space backend for free Wan/VACE generation attempts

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
4. Use a recommended free Hugging Face Wan/VACE Space to generate an MP4.
5. Import the generated MP4 back into VCME.
6. Show before/after media and save the job record.

## External AI Workflow

Use `Backend = hf_space` for the automated free generation path:

1. Choose a mode.
2. Upload source footage if the mode needs it.
3. Write the prompt.
4. Click `Generate`.
5. Wait for the Hugging Face Space queue.
6. Review and download the generated output video.

This calls public Hugging Face Spaces through `gradio_client`. Free Spaces can be queued, asleep, rate-limited, or temporarily unavailable. If automated generation fails, use `Backend = external_ai`.

For `video_to_video`, VCME first tries the VACE Fast Space. If that public Space rejects the video gallery request, VCME falls back to extracting the first frame and using Wan2.1 Fast image-to-video. This keeps the demo automated, but precise local text replacement still needs a future mask/inpainting workflow.

## Mask Workflow

VCME now supports optional mask input:

- white area: edit/regenerate
- black area: preserve

The mask is saved into the VCU-lite request as `M`. Current free Hugging Face Spaces do not reliably accept masks for precise video inpainting, so the first mask milestone records and previews the mask instead of guaranteeing masked generation. This prepares the project for a future mask/inpainting backend.

Use `Backend = external_ai` for the manual free generation fallback:

1. Choose a mode.
2. Upload source footage if the mode needs it.
3. Write the prompt.
4. Click `Prepare external AI request`.
5. Copy the prompt and open one of the recommended Hugging Face links.
6. Generate and download an MP4 from the external Space.
7. Upload that MP4 into VCME using `Upload the AI-generated MP4 from Hugging Face`.
8. Click `Import generated output`.

This keeps the project free while still producing real AI-generated video.

`external_ai` is not an internal model runner. It prepares the structured request and imports the generated result after a free external Wan/VACE Space creates the MP4.

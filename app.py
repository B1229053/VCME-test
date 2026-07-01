from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from vcme.backends import get_backend
from vcme.schema import FootageInput, VCURequest, VCUResult
from vcme.storage import create_job_id, save_job_record, save_uploaded_file


load_dotenv()

ROOT = Path(__file__).resolve().parent
UPLOAD_DIR = ROOT / "data" / "uploads"
OUTPUT_DIR = ROOT / "data" / "outputs"

VIDEO_EXTENSIONS = {".mp4", ".mov", ".webm", ".mkv"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg"}

EXTERNAL_GENERATORS = {
    "text_to_video": [
        {
            "name": "Wan2.1 official Space",
            "url": "https://huggingface.co/spaces/Wan-AI/Wan2.1",
            "note": "Best first try for text prompts and general Wan demos.",
        },
        {
            "name": "Wan2.1 Fast",
            "url": "https://huggingface.co/spaces/multimodalart/wan2-1-fast",
            "note": "Fast community Space, useful when the official Space is queued.",
        },
    ],
    "image_to_video": [
        {
            "name": "Wan2.1 Fast",
            "url": "https://huggingface.co/spaces/multimodalart/wan2-1-fast",
            "note": "Upload an image and prompt to generate a short MP4.",
        },
        {
            "name": "Wan2.1 VACE Fast",
            "url": "https://huggingface.co/spaces/linoyts/wan2-1-VACE-fast",
            "note": "Closest to the VACE direction; useful for reference/transition style demos.",
        },
    ],
    "video_to_video": [
        {
            "name": "Wan2.1 VACE Fast",
            "url": "https://huggingface.co/spaces/linoyts/wan2-1-VACE-fast",
            "note": "Main VACE-like external path for the project demo.",
        },
        {
            "name": "Wan2.1 official Space",
            "url": "https://huggingface.co/spaces/Wan-AI/Wan2.1",
            "note": "Fallback official Wan Space when VACE Fast is unavailable.",
        },
    ],
}


def render_output_media(path: Path, placeholder: st.delta_generator.DeltaGenerator) -> None:
    if path.suffix.lower() in VIDEO_EXTENSIONS:
        placeholder.video(str(path))
        st.download_button(
            "Download output video",
            data=path.read_bytes(),
            file_name=path.name,
            mime="video/mp4",
        )
    elif path.suffix.lower() in IMAGE_EXTENSIONS:
        placeholder.image(str(path))
    else:
        placeholder.code(path.read_text(encoding="utf-8"), language="text")


def render_external_workflow(request: VCURequest, placeholder: st.delta_generator.DeltaGenerator) -> None:
    st.subheader("External AI Generation")
    st.caption("Use a free Wan/VACE Space to generate the MP4, then import it back here.")

    st.markdown("**Copy this prompt into the generator:**")
    st.code(request.text, language="text")

    st.markdown("**VCU-lite request:**")
    st.json(request.model_dump(mode="json"))

    generators = EXTERNAL_GENERATORS[request.mode]
    st.markdown("**Recommended free generators:**")
    for generator in generators:
        st.markdown(f"- [{generator['name']}]({generator['url']}) - {generator['note']}")

    selected_generator_name = st.selectbox(
        "Generator used",
        [generator["name"] for generator in generators],
        key=f"{request.task_id}-external-generator",
    )
    selected_generator = next(
        generator for generator in generators if generator["name"] == selected_generator_name
    )

    if request.footage is not None:
        st.info(
            "Use the uploaded source file from the Input panel as F. "
            "If the external generator does not accept video input, use image-to-video with a key frame."
        )
        st.code(request.footage.path, language="text")

    if st.button("Clear external request", key=f"{request.task_id}-clear"):
        st.session_state.pop("external_request", None)
        st.session_state.pop("external_completed_result", None)
        st.rerun()

    generated_file = st.file_uploader(
        "Upload the AI-generated MP4 from Hugging Face",
        type=["mp4", "mov", "webm", "mkv"],
        key=f"{request.task_id}-external-output",
    )

    if st.button("Import generated output", type="primary", key=f"{request.task_id}-import"):
        if generated_file is None:
            st.error("Upload the generated MP4 before importing.")
            return

        output_path = save_uploaded_file(
            generated_file,
            OUTPUT_DIR,
            f"{request.task_id}-external",
        )
        result = VCUResult(
            **request.model_dump(),
            status="completed",
            output=str(output_path),
            external_generator=selected_generator["name"],
            external_generator_url=selected_generator["url"],
            completed_at=datetime.utcnow(),
        )
        save_job_record(result)
        st.session_state["external_completed_result"] = result.model_dump(mode="json")
        placeholder.video(str(output_path))
        st.download_button(
            "Download imported output video",
            data=output_path.read_bytes(),
            file_name=output_path.name,
            mime="video/mp4",
        )
        st.success(f"External AI job saved: {result.task_id}")
        st.code(str(result.job_record_path), language="text")


st.set_page_config(page_title="VCME-test", page_icon="VCME", layout="wide")

st.title("VCME-test")
st.caption("A VCU-inspired short video editing demo.")

with st.sidebar:
    st.header("Generation")
    mode = st.selectbox(
        "Mode",
        ("video_to_video", "image_to_video", "text_to_video"),
        index=0,
    )
    backend_options = ("hf_space", "external_ai", "demo_video", "mock", "replicate")
    default_backend = os.getenv("VCME_DEFAULT_BACKEND", "hf_space")
    backend_name = st.selectbox(
        "Backend",
        backend_options,
        index=backend_options.index(default_backend) if default_backend in backend_options else 0,
    )
    st.divider()
    if backend_name == "hf_space":
        st.caption("Automated free path: call Hugging Face Wan/VACE Spaces directly.")
        if mode == "video_to_video":
            st.warning(
                "Free VACE Spaces can attempt video-conditioned generation, but precise local edits "
                "like changing one shirt character may still fail without a mask/inpainting model."
            )
    elif backend_name == "external_ai":
        st.caption("Main path: prepare VCU-lite, use a free Wan/VACE Space, then import MP4.")
    elif backend_name == "demo_video":
        st.caption("Demo backend creates a real MP4 locally for presentation flow.")
    elif backend_name == "mock":
        st.caption("Mock backend only tests the app flow. It does not generate video.")
    else:
        st.caption("Replicate backend needs REPLICATE_API_TOKEN and model settings in .env.")
    st.caption("Mask support is reserved for the next milestone.")

uploaded_file = None
if mode != "text_to_video":
    uploaded_file = st.file_uploader(
        "Upload a short video or image",
        type=["mp4", "mov", "webm", "mkv", "png", "jpg", "jpeg"],
    )

prompt = st.text_area(
    "Prompt",
    value="Turn this clip into a cinematic rainy cyberpunk street scene.",
    height=110,
)

button_label = "Prepare external AI request" if backend_name == "external_ai" else "Generate"
generate = st.button(button_label, type="primary")

left, right = st.columns(2)

with left:
    st.subheader("Input")
    if uploaded_file is not None:
        media_type = "image" if uploaded_file.type.startswith("image") else "video"
        if media_type == "image":
            st.image(uploaded_file)
        else:
            st.video(uploaded_file)
    elif mode == "text_to_video":
        st.info("No source media is needed for text-to-video mode.")
    else:
        st.info("Upload a short source file to preview it here.")

with right:
    st.subheader("Output")
    output_placeholder = st.empty()
    if backend_name == "external_ai":
        if "external_request" in st.session_state:
            pending_request = VCURequest.model_validate(st.session_state["external_request"])
            render_external_workflow(pending_request, output_placeholder)
        else:
            st.info(
                "External AI mode does not generate inside VCME. "
                "Click Prepare external AI request, then use a free Hugging Face Wan/VACE Space "
                "and import the generated MP4 here."
            )

if generate:
    if mode != "text_to_video" and uploaded_file is None:
        st.error("Please upload an image or short video for this mode.")
        st.stop()

    job_id = create_job_id()
    footage = None

    if uploaded_file is not None:
        saved_path = save_uploaded_file(uploaded_file, UPLOAD_DIR, job_id)
        footage_type = "image" if uploaded_file.type.startswith("image") else "video"
        footage = FootageInput(type=footage_type, path=str(saved_path))

    request = VCURequest(
        task_id=job_id,
        mode=mode,
        text=prompt.strip(),
        footage=footage,
        mask=None,
        backend=backend_name,
    )

    st.subheader("VCU-lite JSON")
    st.json(request.model_dump(mode="json"))

    if backend_name == "external_ai":
        queued = VCUResult(
            **request.model_dump(),
            status="queued",
        )
        save_job_record(queued)
        st.session_state["external_request"] = request.model_dump(mode="json")
        st.info("External AI request prepared. Use the section above to generate and import the MP4.")
        st.rerun()

    backend = get_backend(backend_name)

    with st.spinner(f"Running {backend_name} backend..."):
        result = backend.generate(request, OUTPUT_DIR)
        save_job_record(result)

    if result.output and Path(result.output).exists():
        output_path = Path(result.output)
        render_output_media(output_path, output_placeholder)
    else:
        output_placeholder.warning("No output media was produced.")

    if result.status == "completed":
        st.success(f"Job saved: {result.task_id}")
    else:
        st.error(result.error or "Generation failed.")
    st.code(str(result.job_record_path), language="text")

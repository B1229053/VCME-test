from __future__ import annotations

import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from vcme.backends import get_backend
from vcme.schema import FootageInput, VCURequest
from vcme.storage import create_job_id, save_job_record, save_uploaded_file


load_dotenv()

ROOT = Path(__file__).resolve().parent
UPLOAD_DIR = ROOT / "data" / "uploads"
OUTPUT_DIR = ROOT / "data" / "outputs"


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
    backend_options = ("demo_video", "mock", "replicate")
    default_backend = os.getenv("VCME_DEFAULT_BACKEND", "demo_video")
    backend_name = st.selectbox(
        "Backend",
        backend_options,
        index=backend_options.index(default_backend) if default_backend in backend_options else 0,
    )
    st.divider()
    if backend_name == "demo_video":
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

generate = st.button("Generate", type="primary")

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

    backend = get_backend(backend_name)

    with st.spinner(f"Running {backend_name} backend..."):
        result = backend.generate(request, OUTPUT_DIR)
        save_job_record(result)

    if result.output and Path(result.output).exists():
        output_path = Path(result.output)
        if output_path.suffix.lower() in {".mp4", ".mov", ".webm", ".mkv"}:
            output_placeholder.video(str(output_path))
            st.download_button(
                "Download output video",
                data=output_path.read_bytes(),
                file_name=output_path.name,
                mime="video/mp4",
            )
        elif output_path.suffix.lower() in {".png", ".jpg", ".jpeg"}:
            output_placeholder.image(str(output_path))
        else:
            output_placeholder.code(output_path.read_text(encoding="utf-8"), language="text")
    else:
        output_placeholder.warning("No output media was produced.")

    if result.status == "completed":
        st.success(f"Job saved: {result.task_id}")
    else:
        st.error(result.error or "Generation failed.")
    st.code(str(result.job_record_path), language="text")

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from vcme.backends import get_backend
from vcme.schema import FootageInput, MaskInput, VCURequest, VCUResult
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
            "note": "文字生成影片的優先嘗試項目。",
        },
        {
            "name": "Wan2.1 Fast",
            "url": "https://huggingface.co/spaces/multimodalart/wan2-1-fast",
            "note": "官方 Space 排隊時的備援。",
        },
    ],
    "image_to_video": [
        {
            "name": "Wan2.1 Fast",
            "url": "https://huggingface.co/spaces/multimodalart/wan2-1-fast",
            "note": "上傳圖片與提示詞，產生短影片。",
        },
        {
            "name": "Wan2.1 VACE Fast",
            "url": "https://huggingface.co/spaces/linoyts/wan2-1-VACE-fast",
            "note": "比較接近 VACE 概念，適合參考圖或轉場展示。",
        },
    ],
    "video_to_video": [
        {
            "name": "Wan2.1 VACE Fast",
            "url": "https://huggingface.co/spaces/linoyts/wan2-1-VACE-fast",
            "note": "最接近 VACE 的外部生成路線。",
        },
        {
            "name": "Wan2.1 official Space",
            "url": "https://huggingface.co/spaces/Wan-AI/Wan2.1",
            "note": "VACE Fast 不可用時的官方備援。",
        },
    ],
}

MODE_LABELS = {
    "video_to_video": "影片轉影片",
    "image_to_video": "圖片轉影片",
    "text_to_video": "文字生影片",
}

BACKEND_LABELS = {
    "hf_space": "自動 Hugging Face 免費生成",
    "external_ai": "外部生成後匯入",
    "demo_video": "本機展示影片",
    "mock": "流程測試 mock",
    "replicate": "Replicate API",
}


def render_output_media(path: Path, placeholder: st.delta_generator.DeltaGenerator) -> None:
    if path.suffix.lower() in VIDEO_EXTENSIONS:
        placeholder.video(str(path))
        st.download_button(
            "下載輸出影片",
            data=path.read_bytes(),
            file_name=path.name,
            mime="video/mp4",
        )
    elif path.suffix.lower() in IMAGE_EXTENSIONS:
        placeholder.image(str(path))
    else:
        placeholder.code(path.read_text(encoding="utf-8"), language="text")


def render_external_workflow(request: VCURequest, placeholder: st.delta_generator.DeltaGenerator) -> None:
    st.subheader("外部 AI 生成")
    st.caption("使用免費 Wan/VACE Space 生成 MP4，完成後再匯回 VCME。")

    st.markdown("**複製這段提示詞到外部生成器：**")
    st.code(request.text, language="text")

    st.markdown("**VCU-lite 任務資料：**")
    st.json(request.model_dump(mode="json"))

    generators = EXTERNAL_GENERATORS[request.mode]
    st.markdown("**推薦免費生成器：**")
    for generator in generators:
        st.markdown(f"- [{generator['name']}]({generator['url']}) - {generator['note']}")

    selected_generator_name = st.selectbox(
        "實際使用的生成器",
        [generator["name"] for generator in generators],
        key=f"{request.task_id}-external-generator",
    )
    selected_generator = next(
        generator for generator in generators if generator["name"] == selected_generator_name
    )

    if request.footage is not None:
        st.info(
            "請把左側輸入區的來源素材當作 F 使用。"
            "如果外部生成器不支援影片輸入，可以先截取關鍵影格改走圖片轉影片。"
        )
        st.code(request.footage.path, language="text")

    if request.mask is not None:
        st.warning(
            "這筆任務包含遮罩 M。請找支援 mask / inpainting 的外部工具使用；"
            "一般 Wan/VACE 免費 Space 不一定會真正使用遮罩。"
        )
        st.code(request.mask.path, language="text")

    if st.button("Clear external request", key=f"{request.task_id}-clear"):
        st.session_state.pop("external_request", None)
        st.session_state.pop("external_completed_result", None)
        st.rerun()

    generated_file = st.file_uploader(
        "上傳從 Hugging Face 產生的 MP4",
        type=["mp4", "mov", "webm", "mkv"],
        key=f"{request.task_id}-external-output",
    )

    if st.button("Import generated output", type="primary", key=f"{request.task_id}-import"):
        if generated_file is None:
            st.error("請先上傳生成後的 MP4。")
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
            "下載匯入影片",
            data=output_path.read_bytes(),
            file_name=output_path.name,
            mime="video/mp4",
        )
        st.success(f"外部 AI 任務已儲存：{result.task_id}")
        st.code(str(result.job_record_path), language="text")


st.set_page_config(page_title="VCME-test", page_icon="VCME", layout="wide")

st.title("VCME-test")
st.caption("參考 VACE / VCU 概念的短影片 AI 編輯 demo。")

with st.sidebar:
    st.header("生成設定")
    mode = st.selectbox(
        "編輯模式",
        ("video_to_video", "image_to_video", "text_to_video"),
        index=0,
        format_func=lambda value: MODE_LABELS[value],
    )
    backend_options = ("hf_space", "external_ai", "demo_video", "mock", "replicate")
    default_backend = os.getenv("VCME_DEFAULT_BACKEND", "hf_space")
    backend_name = st.selectbox(
        "生成後端",
        backend_options,
        index=backend_options.index(default_backend) if default_backend in backend_options else 0,
        format_func=lambda value: BACKEND_LABELS[value],
    )
    st.divider()
    if backend_name == "hf_space":
        st.caption("自動免費路線：直接呼叫 Hugging Face Wan/VACE Spaces。")
        if mode == "video_to_video":
            st.warning(
                "免費 VACE Space 可以嘗試影片條件生成，但像只改衣服上一個字這種精準局部修改，"
                "仍可能需要 mask / inpainting 後端。"
            )
    elif backend_name == "external_ai":
        st.caption("準備 VCU-lite，使用外部免費工具生成後再匯入 MP4。")
    elif backend_name == "demo_video":
        st.caption("本機產生展示用 MP4，不是真 AI 模型。")
    elif backend_name == "mock":
        st.caption("只測流程，不生成影片。")
    else:
        st.caption("需要在 .env 設定 REPLICATE_API_TOKEN 和模型參數。")
    st.caption("遮罩規則：白色 = 要修改，黑色 = 保留。")

uploaded_file = None
if mode != "text_to_video":
    uploaded_file = st.file_uploader(
        "上傳來源影片或圖片",
        type=["mp4", "mov", "webm", "mkv", "png", "jpg", "jpeg"],
    )

mask_uploaded_file = None
use_mask = False
if mode != "text_to_video":
    use_mask = st.checkbox("啟用遮罩 M", value=False)
    if use_mask:
        mask_uploaded_file = st.file_uploader(
            "上傳遮罩圖或遮罩影片",
            type=["mp4", "mov", "webm", "mkv", "png", "jpg", "jpeg"],
            help="白色區域代表要修改，黑色區域代表保留。第一版會先把遮罩寫進 VCU-lite。",
        )

prompt = st.text_area(
    "提示詞",
    value="Turn this clip into a cinematic rainy cyberpunk street scene.",
    height=110,
)

button_label = "準備外部 AI 任務" if backend_name == "external_ai" else "生成"
generate = st.button(button_label, type="primary")

left, right = st.columns(2)

with left:
    st.subheader("輸入")
    if uploaded_file is not None:
        media_type = "image" if uploaded_file.type.startswith("image") else "video"
        if media_type == "image":
            st.image(uploaded_file)
        else:
            st.video(uploaded_file)
    elif mode == "text_to_video":
        st.info("文字生影片不需要來源素材。")
    else:
        st.info("請上傳短影片或圖片，這裡會顯示預覽。")

    if mask_uploaded_file is not None:
        st.subheader("遮罩 M")
        mask_media_type = "image" if mask_uploaded_file.type.startswith("image") else "video"
        if mask_media_type == "image":
            st.image(mask_uploaded_file)
        else:
            st.video(mask_uploaded_file)
        st.caption("白色區域會被視為要修改，黑色區域會被視為保留。")

with right:
    st.subheader("輸出")
    output_placeholder = st.empty()
    if backend_name == "external_ai":
        if "external_request" in st.session_state:
            pending_request = VCURequest.model_validate(st.session_state["external_request"])
            render_external_workflow(pending_request, output_placeholder)
        else:
            st.info(
                "外部 AI 模式不會直接在 VCME 內生成。"
                "請先按「準備外部 AI 任務」，再用免費 Hugging Face Wan/VACE Space 生成，"
                "最後把 MP4 匯回這裡。"
            )

if generate:
    if mode != "text_to_video" and uploaded_file is None:
        st.error("這個模式需要先上傳圖片或短影片。")
        st.stop()

    if use_mask and mask_uploaded_file is None:
        st.error("已啟用遮罩，請先上傳遮罩圖或遮罩影片。")
        st.stop()

    job_id = create_job_id()
    footage = None
    mask = None

    if uploaded_file is not None:
        saved_path = save_uploaded_file(uploaded_file, UPLOAD_DIR, job_id)
        footage_type = "image" if uploaded_file.type.startswith("image") else "video"
        footage = FootageInput(type=footage_type, path=str(saved_path))

    if mask_uploaded_file is not None:
        saved_mask_path = save_uploaded_file(mask_uploaded_file, UPLOAD_DIR, f"{job_id}-mask")
        mask = MaskInput(
            path=str(saved_mask_path),
            description="White areas should be edited; black areas should be preserved.",
        )

    request = VCURequest(
        task_id=job_id,
        mode=mode,
        text=prompt.strip(),
        footage=footage,
        mask=mask,
        backend=backend_name,
    )

    st.subheader("VCU-lite JSON")
    st.json(request.model_dump(mode="json"))

    if mask is not None and backend_name in {"hf_space", "demo_video", "mock"}:
        st.warning(
            "這筆任務已包含遮罩 M，但目前這個後端不會真正使用遮罩做局部 inpainting；"
            "遮罩會先被記錄在 VCU-lite，方便下一階段接 mask/inpainting 後端。"
        )

    if backend_name == "external_ai":
        queued = VCUResult(
            **request.model_dump(),
            status="queued",
        )
        save_job_record(queued)
        st.session_state["external_request"] = request.model_dump(mode="json")
        st.info("外部 AI 任務已準備完成。請使用右側流程生成並匯入 MP4。")
        st.rerun()

    backend = get_backend(backend_name)

    with st.spinner(f"正在執行 {BACKEND_LABELS.get(backend_name, backend_name)}..."):
        result = backend.generate(request, OUTPUT_DIR)
        save_job_record(result)

    if result.output and Path(result.output).exists():
        output_path = Path(result.output)
        render_output_media(output_path, output_placeholder)
    else:
        output_placeholder.warning("沒有產生輸出媒體。")

    if result.status == "completed":
        st.success(f"任務已儲存：{result.task_id}")
    else:
        st.error(result.error or "生成失敗。")
    st.code(str(result.job_record_path), language="text")

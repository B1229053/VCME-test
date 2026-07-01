from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import BinaryIO

from vcme.schema import VCUResult


ROOT = Path(__file__).resolve().parents[1]
JOB_DIR = ROOT / "data" / "jobs"


def create_job_id() -> str:
    return datetime.utcnow().strftime("%Y%m%d-%H%M%S-%f")


def save_uploaded_file(uploaded_file: BinaryIO, upload_dir: Path, job_id: str) -> Path:
    upload_dir.mkdir(parents=True, exist_ok=True)
    original_name = getattr(uploaded_file, "name", "input")
    suffix = Path(original_name).suffix or ".bin"
    target = upload_dir / f"{job_id}{suffix.lower()}"

    with target.open("wb") as handle:
        handle.write(uploaded_file.getbuffer())

    return target


def save_job_record(result: VCUResult) -> VCUResult:
    JOB_DIR.mkdir(parents=True, exist_ok=True)
    target = JOB_DIR / f"{result.task_id}.json"
    result.job_record_path = str(target)
    target.write_text(
        json.dumps(result.model_dump(mode="json"), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return result


def copy_media(source: str, output_dir: Path, job_id: str) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    source_path = Path(source)
    target = output_dir / f"{job_id}-mock{source_path.suffix.lower()}"
    shutil.copy2(source_path, target)
    return target


"""Optional user-selected images stored in the current local account database.
Only this setting is written; cloud_state's existing allowlist excludes it.
"""
import base64
import hashlib
import io
from pathlib import Path
from PIL import Image, ImageOps, UnidentifiedImageError

def key(kind,record):
    if kind=="honor":return f"record_image:honor:{record['id']}"
    if kind not in ("knowledge","gift"):raise ValueError("invalid record kind")
    ident=record["id"] if kind=="knowledge" else record["day"]
    title_hash=hashlib.sha256(record["title"].encode()).hexdigest()[:20]
    return f"record_image:{kind}:{ident}:{title_hash}"

def import_image(store,kind,record,path):
    file=Path(path)
    if file.stat().st_size>15*1024*1024:raise ValueError("15MB 이하 이미지 파일을 선택해 주세요.")
    try:
        source=Image.open(file)
    except Image.DecompressionBombError as exc:
        raise ValueError("이미지 크기가 너무 큽니다.") from exc
    with source:
        if source.width*source.height>24_000_000:raise ValueError("이미지 크기가 너무 큽니다.")
        image=ImageOps.exif_transpose(source).convert("RGB")
        image.thumbnail((640,440),Image.Resampling.LANCZOS)
        output=io.BytesIO();image.save(output,"JPEG",quality=88,optimize=True)
    store.set(key(kind,record),base64.b64encode(output.getvalue()).decode("ascii"))

def remove(store,kind,record):
    store.set(key(kind,record),"")

def load(store,kind,record,size):
    encoded=store.get(key(kind,record),"")
    if not encoded:return None
    try:
        with Image.open(io.BytesIO(base64.b64decode(encoded,validate=True))) as im:
            # Preserve the uploaded aspect ratio and use the themed picture
            # box only for fitting; do not crop the subject.
            image=ImageOps.contain(im.convert("RGB"),size,Image.Resampling.LANCZOS)
        return ImageOps.pad(image,size,color="#252a38",method=Image.Resampling.LANCZOS)
    except (ValueError,OSError,UnidentifiedImageError):return None

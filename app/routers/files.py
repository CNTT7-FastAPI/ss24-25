import os
import uuid
import shutil
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException, status
from fastapi.responses import FileResponse, JSONResponse

router = APIRouter(
    prefix="/api/files",
    tags=["File Upload"]
)

# Directory to store uploaded files
BASE_UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "uploads"
BASE_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
# Allowed extensions and MIME types
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".pdf", ".docx", ".zip"}
ALLOWED_MIME_TYPES = {
    "image/png",
    "image/jpeg",
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/zip",
    "application/x-zip-compressed",
}

@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_file(file: UploadFile = File(..., description="File to upload")):
    """Upload a file via form‑data, validate, store with a UUID filename.

    Returns a JSON payload containing the original name, the generated name,
    and a public URL (served via a static mount in `main.py`).
    """
    # Validate extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Extension '{ext}' not allowed."
        )
    # Validate MIME type
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"MIME type '{file.content_type}' not allowed."
        )
    # Generate unique filename
    unique_name = f"{uuid.uuid4()}{ext}"
    destination = BASE_UPLOAD_DIR / unique_name
    # Save file to disk
    try:
        with open(destination, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to store file."
        ) from e
    finally:
        await file.close()
    public_url = f"/static/files/{unique_name}"
    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content={
            "original_name": file.filename,
            "saved_name": unique_name,
            "url": public_url,
            "content_type": file.content_type,
        },
    )

@router.get("/download/{filename}")
def download_file(filename: str):
    """Download a previously uploaded file.

    Returns the file as a ``FileResponse`` or a 404 if not found.
    """
    file_path = BASE_UPLOAD_DIR / filename
    if not file_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    return FileResponse(path=file_path, filename=filename)

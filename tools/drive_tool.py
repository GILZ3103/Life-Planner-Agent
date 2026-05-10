"""
tools/drive_tool.py — async Google Drive wrapper using Google API Python client.
Credentials come from DRIVE_MCP_CONFIG in .env as JSON:
  {"client_id": "...", "client_secret": "...", "refresh_token": "..."}
"""

import asyncio
import io
import json
import os

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload, MediaIoBaseUpload

from core.logger import log_session, log_error

_config = json.loads(os.getenv("DRIVE_MCP_CONFIG", "{}"))


def _build_service():
    if not _config.get("refresh_token"):
        raise RuntimeError("DRIVE_MCP_CONFIG missing refresh_token — fill in .env")
    creds = Credentials(
        token=None,
        refresh_token=_config["refresh_token"],
        client_id=_config.get("client_id"),
        client_secret=_config.get("client_secret"),
        token_uri="https://oauth2.googleapis.com/token",
    )
    return build("drive", "v3", credentials=creds)


def _get_or_create_folder(service, folder_name: str) -> str:
    q = (
        f"name='{folder_name}' "
        "and mimeType='application/vnd.google-apps.folder' "
        "and trashed=false"
    )
    result = service.files().list(q=q, fields="files(id)", pageSize=1).execute()
    files = result.get("files", [])
    if files:
        return files[0]["id"]
    folder = service.files().create(
        body={"name": folder_name, "mimeType": "application/vnd.google-apps.folder"},
        fields="id",
    ).execute()
    return folder["id"]


def _do_save(name: str, content: str, folder: str) -> str:
    service = _build_service()
    folder_id = _get_or_create_folder(service, folder)
    media = MediaIoBaseUpload(
        io.BytesIO(content.encode("utf-8")), mimetype="text/plain"
    )
    result = service.files().create(
        body={"name": name, "parents": [folder_id]},
        media_body=media,
        fields="id,webViewLink",
    ).execute()
    return result.get("webViewLink") or result.get("id", "")


def _do_read(file_id: str) -> str:
    service = _build_service()
    buf = io.BytesIO()
    request = service.files().get_media(fileId=file_id)
    downloader = MediaIoBaseDownload(buf, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()
    return buf.getvalue().decode("utf-8")


async def save_file(name: str, content: str, folder: str) -> str:
    log_session("drive_tool", "save_file", f"name={name} folder={folder}")
    try:
        return await asyncio.to_thread(_do_save, name, content, folder)
    except Exception as e:
        log_error("drive_tool", e)
        raise


async def read_file(file_id: str) -> str:
    log_session("drive_tool", "read_file", f"file_id={file_id}")
    try:
        return await asyncio.to_thread(_do_read, file_id)
    except Exception as e:
        log_error("drive_tool", e)
        raise

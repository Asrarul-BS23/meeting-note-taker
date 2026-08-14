from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.exceptions import MeetingNotFoundError, SessionAlreadyActiveError, SessionNotActiveError
from backend.app.schemas.meeting import MeetingInstanceSchema
from backend.app.schemas.session import MicMuteUpdateSchema
from backend.app.services import meeting_service
from backend.app.services.session_manager import session_manager
from backend.app.ws.manager import ws_manager

router = APIRouter(prefix="/api/v1/sessions", tags=["sessions"])


@router.post("/{meeting_id}/start", response_model=MeetingInstanceSchema)
async def start_session(
    meeting_id: int, db: Session = Depends(get_db)
) -> MeetingInstanceSchema:
    try:
        meeting_service.get_meeting(db, meeting_id)
        instance = meeting_service.resolve_or_create_instance(db, meeting_id)
        if instance.status == "live":
            raise HTTPException(status_code=409, detail="Meeting is already live")
        await session_manager.start(instance.id, db)
    except MeetingNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except SessionAlreadyActiveError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    db.refresh(instance)
    return MeetingInstanceSchema.model_validate(instance)


@router.post("/{instance_id}/stop", response_model=MeetingInstanceSchema)
async def stop_session(
    instance_id: int, db: Session = Depends(get_db)
) -> MeetingInstanceSchema:
    try:
        instance = meeting_service.get_instance(db, instance_id)
        await session_manager.stop(instance_id, db)
    except MeetingNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except SessionNotActiveError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    db.refresh(instance)
    return MeetingInstanceSchema.model_validate(instance)


@router.post("/{instance_id}/mic-mute")
async def set_mic_mute(instance_id: int, payload: MicMuteUpdateSchema) -> dict:
    try:
        session_manager.set_mic_muted(instance_id, payload.muted)
    except SessionNotActiveError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return {"instance_id": instance_id, "muted": payload.muted}


@router.get("/{instance_id}/status")
async def session_status(instance_id: int) -> dict:
    return {
        "instance_id": instance_id,
        "is_active": session_manager.is_active(instance_id),
        "viewer_count": ws_manager.count(instance_id),
    }


@router.websocket("/ws/{instance_id}")
async def websocket_endpoint(instance_id: int, websocket: WebSocket) -> None:
    await ws_manager.connect(instance_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(instance_id, websocket)

"""WebSocket endpoint for the studio real-time system.

Per speech-state-machine-and-queue.md + discussion-lifecycle-and-timer.md:
- JWT-authenticated connections, mapped to DiscussionSeat
- Message protocol: HAND_RAISE, HAND_LOWER, INVITE_TO_SPEAK, END_SPEECH,
  SET_TIMER, START_DISCUSSION, END_DISCUSSION
- Connection lifecycle: join → heartbeat → disconnect → cleanup
"""

import json
from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query

from app.application.services.studio_manager import studio
from app.domain.enums.discussion_status import DiscussionStatus
from app.domain.enums.speech_state import SpeechState
from app.domain.exceptions.discussion import DiscussionNotFoundError
from app.infrastructure.auth.jwt import decode_token
from app.infrastructure.db.connection import get_connection
from app.infrastructure.repositories.discussion_repo import DiscussionRepository
from app.infrastructure.repositories.discussion_seat_repo import DiscussionSeatRepository
from app.shared.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()

HEARTBEAT_INTERVAL = 30  # seconds


@router.websocket("/ws/discussions/{discussion_id}")
async def discussion_websocket(
    websocket: WebSocket,
    discussion_id: int,
    token: str = Query(..., description="JWT access token"),
    seat_id: int = Query(..., description="Seat ID"),
    is_host: bool = Query(False, description="Whether this connection is the host"),
):
    """Studio WebSocket endpoint.

    Query params:
        token: JWT access_token for authentication
        seat_id: DiscussionSeat ID this connection represents
        is_host: Whether the connection is the discussion host (creator)
    """
    # Authenticate
    try:
        payload = decode_token(token)
        user_id = int(payload["sub"])
    except Exception:
        await websocket.close(code=4001, reason="Invalid JWT")
        return

    # Load discussion and seat
    conn = get_connection()
    disc_repo = DiscussionRepository(conn)
    seat_repo = DiscussionSeatRepository(conn)

    discussion = disc_repo.find_by_id(discussion_id)
    if not discussion:
        await websocket.close(code=4004, reason="Discussion not found")
        return

    seat = seat_repo.find_by_id(seat_id)
    if not seat or seat.discussion_id != discussion_id:
        await websocket.close(code=4004, reason="Seat not found in discussion")
        return

    # Accept connection
    await websocket.accept()
    logger.info(
        f"event=ws_connected discussion_id={discussion_id} "
        f"seat_id={seat_id} user_id={user_id}"
    )

    # Register with StudioManager
    try:
        if is_host and discussion.id not in studio._rooms:
            # First host connection — start the discussion
            seats = seat_repo.find_by_discussion(discussion_id)
            studio.start_discussion(
                discussion=discussion,
                seats=seats,
                host_user_id=user_id,
                host_ws=websocket,
            )
        elif is_host:
            # Host reconnecting
            studio.handle_host_reconnect(discussion_id, websocket)

        session = studio.join_room(discussion_id, seat_id, websocket)
    except ValueError as e:
        await websocket.send_json({"type": "ERROR", "payload": {"message": str(e)}})
        return

    try:
        # Send initial state
        await websocket.send_json({
            "type": "CONNECTED",
            "payload": {
                "discussion_id": discussion_id,
                "seat_id": seat_id,
                "speech_state": session.speech_state.value,
                "discussion_status": discussion.status.value,
            },
        })

        # Message loop
        while True:
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "ERROR",
                    "payload": {"message": "Invalid JSON"},
                })
                continue

            msg_type = msg.get("type", "")

            try:
                response = _handle_message(
                    msg_type=msg_type,
                    payload=msg.get("payload", {}),
                    discussion_id=discussion_id,
                    seat_id=seat_id,
                    is_host=is_host,
                )
                if response:
                    await websocket.send_json(response)
            except DiscussionNotFoundError:
                await websocket.send_json({
                    "type": "ERROR",
                    "payload": {"message": "Discussion not found or not live"},
                })
            except ValueError as e:
                await websocket.send_json({
                    "type": "ERROR",
                    "payload": {"message": str(e)},
                })

    except WebSocketDisconnect:
        logger.info(
            f"event=ws_disconnected discussion_id={discussion_id} seat_id={seat_id}"
        )
        studio.handle_disconnect(discussion_id, seat_id)

        # Persist discussion status if it was ended
        if discussion.status == DiscussionStatus.ENDED:
            disc_repo.update(discussion)
            conn.commit()

    except Exception as e:
        logger.error(
            f"event=ws_error discussion_id={discussion_id} seat_id={seat_id} error={e}"
        )
        studio.handle_disconnect(discussion_id, seat_id)


def _handle_message(
    msg_type: str,
    payload: dict,
    discussion_id: int,
    seat_id: int,
    is_host: bool,
) -> Optional[dict]:
    """Route a WebSocket message to the appropriate StudioManager handler.

    Returns a response dict to send back to the sender, or None.
    """
    # ── Participant actions ──────────────────────────────────
    if msg_type == "HAND_RAISE":
        result = studio.handle_hand_raise(discussion_id, seat_id)
        return {"type": "HAND_RAISE_ACK", "payload": result}

    elif msg_type == "HAND_LOWER":
        result = studio.handle_hand_lower(discussion_id, seat_id)
        return {"type": "HAND_LOWER_ACK", "payload": result}

    elif msg_type == "END_SPEECH":
        result = studio.end_speech(discussion_id, seat_id, reason="manual")
        return {"type": "END_SPEECH_ACK", "payload": result}

    # ── Host-only actions ────────────────────────────────────
    elif msg_type == "INVITE_TO_SPEAK":
        if not is_host:
            return {"type": "ERROR", "payload": {"message": "Host only"}}
        target = payload.get("target_seat_id")
        if not target:
            return {"type": "ERROR", "payload": {"message": "Missing target_seat_id"}}
        result = studio.invite_to_speak(discussion_id, target)
        return {"type": "INVITE_ACK", "payload": result}

    elif msg_type == "SET_TIMER":
        if not is_host:
            return {"type": "ERROR", "payload": {"message": "Host only"}}
        new_remaining = payload.get("new_remaining")
        if new_remaining is None:
            return {"type": "ERROR", "payload": {"message": "Missing new_remaining"}}
        result = studio.set_timer(discussion_id, int(new_remaining))
        return {"type": "SET_TIMER_ACK", "payload": result}

    elif msg_type == "START_DISCUSSION":
        if not is_host:
            return {"type": "ERROR", "payload": {"message": "Host only"}}
        return {"type": "START_DISCUSSION_ACK", "payload": {"status": "live"}}

    elif msg_type == "END_DISCUSSION":
        if not is_host:
            return {"type": "ERROR", "payload": {"message": "Host only"}}
        studio.end_discussion(discussion_id, reason="host_ended")
        return {"type": "END_DISCUSSION_ACK", "payload": {"status": "ended"}}

    # ── Heartbeat ─────────────────────────────────────────────
    elif msg_type == "PING":
        return {"type": "PONG"}

    else:
        return {"type": "ERROR", "payload": {"message": f"Unknown type: {msg_type}"}}

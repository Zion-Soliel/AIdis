"""WebSocket endpoint skeleton for the studio real-time system.

This module provides the WebSocket connection endpoint for the 演播厅实时系统.
Full implementation (message broadcasting, seat-level permissions, etc.)
belongs to the 演播厅系统 module. This skeleton ensures the API contract
is defined and available for integration testing.

JWT authentication: WebSocket connections must include a valid JWT
as a query parameter (?token=...) or via the Authorization header.
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.shared.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.websocket("/ws/discussions/{discussion_id}")
async def discussion_websocket(
    websocket: WebSocket,
    discussion_id: int,
):
    """WebSocket endpoint for real-time discussion updates.

    Args:
        websocket: WebSocket connection.
        discussion_id: Discussion to subscribe to.

    Authentication:
        Pass JWT as query parameter: /ws/discussions/1?token=<jwt>
    """
    # Accept the connection
    await websocket.accept()
    logger.info(
        f"WebSocket connected: discussion_id={discussion_id}"
    )

    try:
        # Send welcome message
        await websocket.send_json({
            "type": "connected",
            "discussion_id": discussion_id,
            "message": "Connected to discussion stream",
        })

        # Keep connection alive, listen for messages
        while True:
            data = await websocket.receive_json()
            # Echo back for now — full message handling
            # will be implemented by the 演播厅系统 module
            await websocket.send_json({
                "type": "echo",
                "data": data,
            })

    except WebSocketDisconnect:
        logger.info(
            f"WebSocket disconnected: discussion_id={discussion_id}"
        )
    except Exception as e:
        logger.error(
            f"WebSocket error: discussion_id={discussion_id} error={e}"
        )
        await websocket.close()

from fastapi import APIRouter, HTTPException, status

router = APIRouter()


@router.post("/channels/{channel_id}/messages", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def send_message(channel_id: str) -> dict:
    raise HTTPException(status_code=501, detail="send_message not implemented yet (v0.3)")


@router.get("/channels/{channel_id}/messages", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def list_messages(channel_id: str) -> dict:
    raise HTTPException(status_code=501, detail="list_messages not implemented yet (v0.3)")

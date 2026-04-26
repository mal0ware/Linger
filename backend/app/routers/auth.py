from fastapi import APIRouter, HTTPException, status

router = APIRouter()


@router.post("/register", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def register() -> dict:
    raise HTTPException(status_code=501, detail="register not implemented yet (v0.2)")


@router.post("/login", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def login() -> dict:
    raise HTTPException(status_code=501, detail="login not implemented yet (v0.2)")


@router.post("/refresh", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def refresh() -> dict:
    raise HTTPException(status_code=501, detail="refresh not implemented yet (v0.2)")

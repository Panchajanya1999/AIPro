from fastapi import APIRouter, HTTPException

from system.verification.liveness import check_liveness

router = APIRouter()


@router.post("/verify-liveness")
async def verify_liveness(timeout: int = 30):
    """
    Endpoint to trigger liveness detection for a candidate.
    """
    try:
        liveness_passed = check_liveness(timeout=timeout)
        if liveness_passed:
            return {"status": "success", "message": "Liveness check passed."}
        else:
            raise HTTPException(
                status_code=400, detail="Liveness check failed. Please try again."
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred: {e}") from e

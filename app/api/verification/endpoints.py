import asyncio
from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter, HTTPException

from system.verification.liveness import check_liveness

router = APIRouter()

# Create a thread pool for blocking operations
executor = ThreadPoolExecutor(max_workers=2)


@router.post("/verify-liveness")
async def verify_liveness(
    timeout: int = 30,
    camera_index: int = 0,
    headless: bool = False
):
    """
    Endpoint to trigger liveness detection for a candidate.
    
    Args:
        timeout: Maximum time in seconds to wait for liveness check (default: 30, max: 60)
        camera_index: Camera device index to use (default: 0)
        headless: If True, disables GUI window display (default: False)
    """
    # Validate parameters
    if not isinstance(timeout, int) or timeout < 1 or timeout > 60:
        raise HTTPException(
            status_code=400,
            detail="Timeout must be an integer between 1 and 60 seconds"
        )
    
    if not isinstance(camera_index, int) or camera_index < 0:
        raise HTTPException(
            status_code=400,
            detail="Camera index must be a non-negative integer"
        )
    
    try:
        # Run the blocking liveness check in a thread pool
        loop = asyncio.get_event_loop()
        liveness_passed = await loop.run_in_executor(
            executor,
            check_liveness,
            timeout,
            camera_index,
            headless
        )
        
        if liveness_passed:
            return {
                "status": "success",
                "message": "Liveness check passed.",
                "timeout_used": timeout,
                "camera_index": camera_index,
                "headless_mode": headless
            }
        else:
            raise HTTPException(
                status_code=400,
                detail="Liveness check failed. Please try again."
            )
    except RuntimeError as e:
        # Handle initialization errors
        raise HTTPException(
            status_code=503,
            detail=f"Service temporarily unavailable: {str(e)}"
        ) from e
    except Exception as e:
        # Handle unexpected errors
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during liveness check"
        ) from e

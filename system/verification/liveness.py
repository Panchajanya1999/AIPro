import logging
import os
import time
from pathlib import Path

import cv2
import dlib
import numpy as np

# Set up logging
logger = logging.getLogger(__name__)

# Initialize dlib's face detector and facial landmark predictor
detector = None
predictor = None


def initialize_dlib():
    """Initialize dlib components with proper error handling."""
    global detector, predictor

    if detector is not None and predictor is not None:
        return True

    try:
        detector = dlib.get_frontal_face_detector()

        # Get the landmark file path relative to this file
        current_dir = Path(__file__).parent
        landmark_path = (
            current_dir / "resources" / "shape_predictor_68_face_landmarks.dat"
        )

        if not landmark_path.exists():
            raise FileNotFoundError(f"Landmark file not found at {landmark_path}")

        predictor = dlib.shape_predictor(str(landmark_path))
        return True
    except Exception as e:
        detector = None
        predictor = None
        raise RuntimeError(f"Failed to initialize dlib components: {e}") from e


# Function to calculate the eye aspect ratio (EAR)
def eye_aspect_ratio(eye):
    a = np.linalg.norm(eye[1] - eye[5])
    b = np.linalg.norm(eye[2] - eye[4])
    c = np.linalg.norm(eye[0] - eye[3])
    ear = (a + b) / (2.0 * c)
    return ear


def check_liveness(timeout=30, camera_index=0, headless=False):
    """
    Performs a liveness check by detecting a blink within a given timeout.

    Args:
        timeout: Maximum time in seconds to wait for blink detection
        camera_index: Camera device index to use (default: 0)
        headless: If True, disables GUI window display (default: False)
    """
    # Initialize dlib components if not already done
    try:
        initialize_dlib()
    except Exception as e:
        raise RuntimeError(f"Liveness check initialization failed: {e}") from e

    ear_threshold = 0.25
    consecutive_frames = 3

    frame_counter = 0
    blink_counter = 0
    cap = None

    try:
        cap = cv2.VideoCapture(camera_index)
        if not cap.isOpened():
            logger.error(
                f"Could not open camera device {camera_index} for liveness check"
            )
            return False

        (l_start, l_end) = (42, 48)
        (r_start, r_end) = (36, 42)

        logger.info("Starting liveness check - waiting for blink detection")
        start_time = time.time()

        while time.time() - start_time < timeout:
            ret, frame = cap.read()
            if not ret:
                break

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            rects = detector(gray, 0)

            if not rects:
                cv2.putText(
                    frame,
                    "No face detected",
                    (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 255),
                    2,
                )

            for rect in rects:
                shape = predictor(gray, rect)
                shape = np.array(
                    [(shape.part(i).x, shape.part(i).y) for i in range(68)]
                )

                left_eye = shape[l_start:l_end]
                right_eye = shape[r_start:r_end]
                left_ear = eye_aspect_ratio(left_eye)
                right_ear = eye_aspect_ratio(right_eye)

                ear = (left_ear + right_ear) / 2.0

                if ear < ear_threshold:
                    frame_counter += 1
                else:
                    if frame_counter >= consecutive_frames:
                        blink_counter += 1
                    frame_counter = 0

                cv2.putText(
                    frame,
                    f"Blinks: {blink_counter}",
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 255),
                    2,
                )

            # Display remaining time
            remaining_time = int(timeout - (time.time() - start_time))
            cv2.putText(
                frame,
                f"Time left: {remaining_time}",
                (10, 90),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255),
                2,
            )

            if not headless:
                cv2.imshow("Liveness Check", frame)

            if blink_counter > 0:
                logger.info("Blink detected - liveness check passed")
                break

            if not headless and cv2.waitKey(1) & 0xFF == ord("q"):
                break
            elif headless:
                # Small delay to prevent CPU spinning in headless mode
                time.sleep(0.03)

        if blink_counter == 0:
            logger.warning(
                f"Liveness check failed: No blink detected within {timeout} seconds"
            )
        else:
            logger.info(
                f"Liveness check completed successfully with {blink_counter} blinks detected"
            )

        return blink_counter > 0

    except Exception as e:
        logger.error(f"Error during liveness check: {e}")
        return False

    finally:
        # Ensure resources are always cleaned up
        if cap is not None:
            cap.release()
        if not headless:
            cv2.destroyAllWindows()
        logger.debug("Camera resources released")

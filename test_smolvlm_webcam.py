"""
Test script for SmolVLM integration with webcam

This script tests the basic functionality of SmolVLM with webcam input
without running a full interview session.
"""

import cv2
import base64
import requests
import json
import time
import argparse

def test_smolvlm_webcam(server_url="http://127.0.0.1:8081/completion", show_preview=True):
    """Test SmolVLM with webcam input."""
    print("Starting SmolVLM webcam test...")
    print(f"Using server at: {server_url}")
    
    # Try different camera indices with V4L2 backend
    max_index = 3  # Test indices 0 to 2
    cap = None
    for index in range(max_index):
        print(f"Trying camera index {index}...")
        cap = cv2.VideoCapture(index, cv2.CAP_V4L2)  # Use V4L2 backend
        if cap.isOpened():
            print(f"Webcam opened successfully at index {index}.")
            break
        cap.release()
    
    if not cap or not cap.isOpened():
        raise RuntimeError("Could not open any webcam. Check permissions or device availability.")
    
    # Print camera properties for debugging
    width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    fps = cap.get(cv2.CAP_PROP_FPS)
    print(f"Camera properties: Width={width}, Height={height}, FPS={fps}")
    
    # Create window for preview if requested, forcing Qt backend
    if show_preview:
        try:
            cv2.namedWindow("Preview", cv2.WINDOW_NORMAL)
            cv2.setWindowProperty("Preview", cv2.WND_PROP_OPENGL, 0)  # Force Qt backend
        except Exception as e:
            print(f"Failed to create preview window: {e}")
            show_preview = False
    
    frame_count = 0  # For saving frames to disk
    try:
        while True:
            ret, frame = cap.read()
            if not ret or frame is None:
                print("Failed to capture frame. Check camera connection.")
                break
            
            # Save the first frame to disk for debugging
            if frame_count == 0:
                cv2.imwrite("debug_frame.jpg", frame)
                print("Saved first frame to debug_frame.jpg for inspection.")
            frame_count += 1
            
            # Show preview
            if show_preview:
                try:
                    cv2.imshow("Preview", frame)
                    cv2.waitKey(30)  # Add a small delay to ensure rendering
                except Exception as e:
                    print(f"Failed to display frame: {e}")
                    show_preview = False
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
                
            print("\nCapturing frame for analysis...")
            
            # Process frame
            frame = cv2.resize(frame, (384, 384))
            
            # Convert to base64
            _, buffer = cv2.imencode('.jpg', frame)
            if buffer is None:
                print("Failed to encode frame to JPEG.")
                continue
            img_base64 = base64.b64encode(buffer).decode('utf-8')
            
            # Prepare request data
            data = {
                "prompt": "<image>\nDescribe what you see in this image, including the person's facial expressions if visible.",
                "image_data": [{"data": img_base64, "id": 0}],
                "stream": False,
                "max_tokens": 256,
                "temperature": 0.7
            }
            
            # Send request to SmolVLM server
            print("Sending request to SmolVLM server...")
            
            try:
                start_time = time.time()
                response = requests.post(server_url, json=data, timeout=10.0)
                end_time = time.time()
                
                if response.status_code == 200:
                    result = response.json()
                    print(f"Response received in {end_time - start_time:.2f} seconds:")
                    if "content" in result:
                        print(f"Analysis: {result['content'].strip()}")
                    else:
                        print(f"Unexpected response format: {result}")
                else:
                    print(f"Error: Server returned status code {response.status_code}")
                    print(response.text)
            except requests.exceptions.RequestException as e:
                print(f"Request error: {e}")
            
            # Wait before next capture
            print("\nWaiting 5 seconds before next capture... (Press 'q' to quit)")
            for i in range(5, 0, -1):
                print(f"{i} seconds remaining...", end="\r")
                if show_preview:
                    if cv2.waitKey(1000) & 0xFF == ord('q'):
                        break
                else:
                    time.sleep(1)
            
    finally:
        # Clean up
        if cap:
            cap.release()
        if show_preview:
            cv2.destroyAllWindows()
        print("\nTest completed.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test SmolVLM with webcam input")
    parser.add_argument("--server", default="http://127.0.0.1:8081/completion", 
                        help="URL of the llama.cpp server running SmolVLM")
    parser.add_argument("--no-preview", action="store_true", 
                        help="Disable webcam preview window")
    
    args = parser.parse_args()
    
    try:
        test_smolvlm_webcam(server_url=args.server, show_preview=not args.no_preview)
    except KeyboardInterrupt:
        print("\nTest interrupted by user.")
    except Exception as e:
        print(f"\nError: {e}")
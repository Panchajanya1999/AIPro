"""
Visual Analysis Module for AIPPro Interview System

This module integrates SmolVLM for real-time visual analysis during interviews.
It captures webcam feed, sends frames to a local SmolVLM server, and analyzes
non-verbal cues from candidates.
"""

import cv2
import base64
import requests
import json
import time
from threading import Thread, Event

class VisualAnalyzer:
    """Analyzes candidate's visual cues during interviews using SmolVLM."""
    
    def __init__(self, server_url="http://127.0.0.1:8081/completion", 
                 interval_ms=500, instruction="Describe the person's body language and facial expressions"):
        self.server_url = server_url
        self.interval_ms = interval_ms
        self.instruction = instruction
        self.cap = None
        self.is_running = False
        self.stop_event = Event()
        self.analysis_thread = None
        self.latest_analysis = ""
        self.analysis_history = []
    
    def start(self):
        """Start the visual analysis process."""
        if self.is_running:
            return
            
        # Initialize webcam
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            raise RuntimeError("Could not open webcam")
            
        self.is_running = True
        self.stop_event.clear()
        self.analysis_thread = Thread(target=self._analysis_loop)
        self.analysis_thread.daemon = True
        self.analysis_thread.start()
        
        print("Visual analysis started")
    
    def stop(self):
        """Stop the visual analysis process."""
        if not self.is_running:
            return
            
        self.stop_event.set()
        if self.analysis_thread:
            self.analysis_thread.join(timeout=2.0)
        
        if self.cap:
            self.cap.release()
            
        self.is_running = False
        print("Visual analysis stopped")
    
    def get_latest_analysis(self):
        """Get the most recent visual analysis."""
        return self.latest_analysis
    
    def get_analysis_history(self):
        """Get the full history of visual analyses."""
        return self.analysis_history
    
    def _analysis_loop(self):
        """Main loop for capturing and analyzing frames."""
        last_process_time = 0
        
        while not self.stop_event.is_set():
            current_time = time.time() * 1000  # Convert to ms
            
            # Check if it's time to process a new frame
            if current_time - last_process_time >= self.interval_ms:
                ret, frame = self.cap.read()
                if not ret:
                    print("Failed to capture frame")
                    time.sleep(0.1)
                    continue
                
                # Process the frame
                analysis = self._process_frame(frame)
                if analysis:
                    self.latest_analysis = analysis
                    self.analysis_history.append({
                        "timestamp": time.time(),
                        "analysis": analysis
                    })
                
                last_process_time = current_time
            
            # Small sleep to prevent CPU hogging
            time.sleep(0.01)
    
    def _process_frame(self, frame):
        """Process a single frame with SmolVLM."""
        try:
            # Resize frame for efficiency
            frame = cv2.resize(frame, (384, 384))
            
            # Convert to base64
            _, buffer = cv2.imencode('.jpg', frame)
            img_base64 = base64.b64encode(buffer).decode('utf-8')
            
            # Prepare request data
            data = {
                "prompt": f"<image>\n{self.instruction}",
                "image_data": [{"data": img_base64, "id": 0}],
                "stream": False,
                "max_tokens": 256,
                "temperature": 0.7
            }
            
            # Send request to SmolVLM server
            response = requests.post(self.server_url, json=data, timeout=10.0)
            
            if response.status_code == 200:
                result = response.json()
                if "content" in result:
                    return result["content"].strip()
            
            return None
            
        except Exception as e:
            print(f"Error processing frame: {e}")
            return None
    
    def set_instruction(self, instruction):
        """Change the instruction given to SmolVLM."""
        self.instruction = instruction
    
    def generate_interview_report(self):
        """Generate a summary report of visual cues throughout the interview."""
        if not self.analysis_history:
            return "No visual analysis data collected during this interview."
        
        # Prepare data for summarization
        all_analyses = [entry["analysis"] for entry in self.analysis_history]
        combined_analyses = "\n".join(all_analyses[-10:])  # Use last 10 analyses
        
        # You could call GPT-4o here to summarize the analyses
        # For now, we'll just return a simple summary
        return {
            "total_observations": len(self.analysis_history),
            "latest_observation": self.latest_analysis,
            "sample_observations": all_analyses[-3:],  # Last 3 observations
            "interview_duration_seconds": self.analysis_history[-1]["timestamp"] - self.analysis_history[0]["timestamp"]
        }


# Example usage
if __name__ == "__main__":
    # Test the visual analyzer
    analyzer = VisualAnalyzer(
        instruction="Describe the person's body language, facial expressions, and any visible emotions."
    )
    
    try:
        analyzer.start()
        print("Visual analysis running. Press Ctrl+C to stop.")
        
        # Run for 30 seconds
        time.sleep(30)
        
        # Get and print the latest analysis
        print("\nLatest analysis:")
        print(analyzer.get_latest_analysis())
        
        # Generate and print report
        print("\nInterview report:")
        report = analyzer.generate_interview_report()
        print(json.dumps(report, indent=2))
        
    except KeyboardInterrupt:
        print("Interrupted by user")
    finally:
        analyzer.stop()

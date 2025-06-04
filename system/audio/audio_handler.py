# system/audio_handler.py

import sounddevice as sd
import numpy as np
import whisper
import scipy.io.wavfile as wavfile
import logging
import time
from typing import Optional, Tuple, Union

import os
from dotenv import load_dotenv

from utils import (
    validate_audio_quality,
    quiet_whisper,
    managed_temp_file
)
from utils.resources.resource_manager import ResourceManager

# Load environment variables
load_dotenv()

# Audio configuration from environment
AUDIO_CHANNELS = int(os.getenv("AUDIO_CHANNELS", "1"))
AUDIO_DTYPE = os.getenv("AUDIO_DTYPE", "float32")


class AudioHandler:
    """Handles audio recording and transcription operations."""
    
    def __init__(self, config, whisper_model=None, logger: Optional[logging.Logger] = None):
        """
        Initialize AudioHandler with configuration and dependencies.
        
        Args:
            config: Application configuration
            whisper_model: Pre-loaded Whisper model (optional)
            logger: Logger instance for logging operations
        """
        self.config = config
        self.logger = logger or logging.getLogger(__name__)
        self._whisper_model = whisper_model
        
        # Audio recording settings
        self.sample_rate = config.sample_rate
        self.channels = AUDIO_CHANNELS  # Mono recording
        self.temp_wav_file = config.temp_wav_file
        
        # Initialize recording state
        self.is_recording = False
        self.recording_buffer = []
        
    @property
    def whisper_model(self):
        """Lazy load Whisper model only when needed."""
        if self._whisper_model is None:
            self.logger.info(f"Loading Whisper model: {self.config.whisper_model}")
            with quiet_whisper():
                self._whisper_model = whisper.load_model(self.config.whisper_model)
        return self._whisper_model
    
    def record_audio(self, resource_manager: Optional[ResourceManager] = None, 
                    auto_retry: bool = True) -> str:
        """
        Record audio from microphone until Enter is pressed.
        
        Args:
            resource_manager: Resource manager for temp file tracking
            auto_retry: Whether to offer retry on quality issues
            
        Returns:
            Path to the recorded audio file
        """
        print("Press Enter to start answering...")
        input()
        print("Recording... Press Enter to stop.")
        
        # Clear any previous recording
        self.recording_buffer = []
        self.is_recording = True
        
        # Callback function for audio stream
        def audio_callback(indata, frames, time_info, status):
            """Callback for audio stream - stores audio data."""
            if status:
                self.logger.warning(f"Audio stream status: {status}")
            if self.is_recording:
                self.recording_buffer.append(indata.copy())
        
        try:
            # Start recording
            start_time = time.time()
            
            with sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                callback=audio_callback,
                dtype=np.float32 if AUDIO_DTYPE == "float32" else np.int16
            ):
                input()  # Wait for Enter to stop
            
            self.is_recording = False
            recording_duration = time.time() - start_time
            self.logger.info(f"Recording completed. Duration: {recording_duration:.2f} seconds")
            
            # Concatenate all audio chunks
            if not self.recording_buffer:
                if auto_retry:
                    print("\nNo audio data recorded.")
                    retry = input("Would you like to try recording again? (y/n): ").strip().lower()
                    if retry == 'y':
                        return self.record_audio(resource_manager, auto_retry)
                raise ValueError("No audio data recorded")
                    
            audio_data = np.concatenate(self.recording_buffer, axis=0)
            
            # Validate audio quality
            is_valid, error_msg = validate_audio_quality(audio_data, self.sample_rate)
            
            if not is_valid:
                self.logger.warning(f"Audio quality issue: {error_msg}")
                
                if auto_retry:
                    print(f"\nWarning: {error_msg}")
                    retry = input("Would you like to try recording again? (y/n): ")
                    if retry.lower() == 'y':
                        return self.record_audio(resource_manager, auto_retry)
                else:
                    # Continue with potentially problematic audio
                    self.logger.warning("Continuing with potentially problematic audio")
            
            # Save audio to file
            audio_file_path = self._save_audio(audio_data, resource_manager)
            return audio_file_path
            
        except KeyboardInterrupt:
            self.logger.info("Recording interrupted by user")
            raise
        except Exception as e:
            self.logger.error(f"Error during audio recording: {e}")
            raise
    
    def _save_audio(self, audio_data: np.ndarray, 
                   resource_manager: Optional[ResourceManager] = None) -> str:
        """
        Save audio data to a WAV file.
        
        Args:
            audio_data: Numpy array of audio data
            resource_manager: Resource manager for temp file tracking
            
        Returns:
            Path to the saved audio file
        """
        try:
            # Convert float32 to int16 for WAV file
            audio_int16 = self._convert_to_int16(audio_data)
            
            if resource_manager:
                # Use configured temp file path
                wavfile.write(self.temp_wav_file, self.sample_rate, audio_int16)
                resource_manager.add_temp_file(self.temp_wav_file)
                self.logger.debug(f"Audio saved to: {self.temp_wav_file}")
                return self.temp_wav_file
            else:
                # Use managed temp file
                with managed_temp_file(suffix='.wav') as temp_wav:
                    wavfile.write(temp_wav, self.sample_rate, audio_int16)
                    self.logger.debug(f"Audio saved to temp file: {temp_wav}")
                    return temp_wav
                    
        except Exception as e:
            self.logger.error(f"Error saving audio file: {e}")
            raise
    
    def _convert_to_int16(self, audio_data: np.ndarray) -> np.ndarray:
        """
        Convert float32 audio to int16 for WAV file compatibility.
        
        Args:
            audio_data: Float32 audio data
            
        Returns:
            Int16 audio data
        """
        # Ensure audio is in range [-1, 1]
        audio_normalized = np.clip(audio_data, -1.0, 1.0)
        
        # Convert to int16
        audio_int16 = (audio_normalized * 32767).astype(np.int16)
        
        return audio_int16
    
    def transcribe_audio(self, audio_path: str, language: str = None) -> str:
        """
        Transcribe audio file using Whisper.
        
        Args:
            audio_path: Path to audio file
            language: Optional language code (e.g., 'en' for English)
            
        Returns:
            Transcribed text
        """
        try:
            self.logger.info(f"Transcribing audio from: {audio_path}")
            
            # Transcribe with Whisper
            result = self.whisper_model.transcribe(
                audio_path,
                language=language,
                fp16=False  # Disable FP16 for better compatibility
            )
            
            transcribed_text = result["text"].strip()
            
            # Validate transcription
            if not transcribed_text or len(transcribed_text) < 5:
                self.logger.warning("Transcription too short or empty")
                return "[No audible response detected]"
            
            # Log transcription confidence if available
            if "segments" in result and result["segments"]:
                avg_confidence = np.mean([
                    segment.get("confidence", 1.0) 
                    for segment in result["segments"]
                ])
                self.logger.debug(f"Average transcription confidence: {avg_confidence:.2f}")
            
            self.logger.info(f"Transcription completed: {len(transcribed_text)} characters")
            return transcribed_text
            
        except FileNotFoundError:
            self.logger.error(f"Audio file not found: {audio_path}")
            raise
        except Exception as e:
            self.logger.error(f"Error during transcription: {e}")
            return "[Transcription failed]"
    
    def record_and_transcribe(self, resource_manager: Optional[ResourceManager] = None,
                            prompt: str = None) -> Tuple[str, str, float]:
        """
        Combined method to record and transcribe audio in one step.
        
        Args:
            resource_manager: Resource manager for temp file tracking
            prompt: Optional prompt to display before recording
            
        Returns:
            Tuple of (transcribed_text, audio_file_path, duration)
        """
        if prompt:
            print(prompt)
        
        # Record audio with timing
        start_time = time.time()
        audio_file = self.record_audio(resource_manager)
        recording_duration = time.time() - start_time
        
        # Transcribe audio
        transcribed_text = self.transcribe_audio(audio_file)
        
        return transcribed_text, audio_file, recording_duration
    
    def get_audio_devices(self) -> dict:
        """
        Get available audio input devices.
        
        Returns:
            Dictionary of device info
        """
        try:
            devices = sd.query_devices()
            input_devices = {}
            
            for idx, device in enumerate(devices):
                if device['max_input_channels'] > 0:
                    input_devices[idx] = {
                        'name': device['name'],
                        'channels': device['max_input_channels'],
                        'sample_rate': device['default_samplerate']
                    }
            
            return input_devices
        except Exception as e:
            self.logger.error(f"Error querying audio devices: {e}")
            return {}
    
    def set_audio_device(self, device_id: int):
        """
        Set specific audio input device.
        
        Args:
            device_id: ID of the audio device to use
        """
        try:
            sd.default.device = device_id
            self.logger.info(f"Audio device set to: {device_id}")
        except Exception as e:
            self.logger.error(f"Error setting audio device: {e}")
            raise
    
    def test_audio_setup(self) -> bool:
        """
        Test audio recording setup.
        
        Returns:
            True if audio setup is working
        """
        try:
            print("Testing audio setup...")
            print("Say something for 2 seconds...")
            
            test_duration = 2  # seconds
            test_recording = sd.rec(
                int(test_duration * self.sample_rate),
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype=np.float32 if AUDIO_DTYPE == "float32" else np.int16
            )
            sd.wait()
            
            # Check if we got audio
            if np.max(np.abs(test_recording)) > 0.001:
                print("✓ Audio setup is working correctly")
                return True
            else:
                print("✗ No audio detected. Please check your microphone.")
                return False
                
        except Exception as e:
            self.logger.error(f"Audio setup test failed: {e}")
            print(f"✗ Audio setup test failed: {e}")
            return False
    
    def cleanup(self):
        """Clean up resources."""
        self.recording_buffer = []
        self.is_recording = False
        self.logger.debug("AudioHandler cleanup completed")

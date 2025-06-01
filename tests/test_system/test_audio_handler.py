# tests/test_system/test_audio_handler.py

"""
Tests for AudioHandler class that handles audio recording and transcription.
"""

import pytest
import numpy as np
from unittest.mock import MagicMock, patch, call
import sounddevice as sd

from system.audio_handler import AudioHandler


class TestAudioHandler:
    """Test suite for AudioHandler class"""
    
    @pytest.fixture
    def audio_handler(self, mock_config, mock_whisper_model, mock_logger):
        """Create AudioHandler instance with mocked dependencies"""
        handler = AudioHandler(mock_config, mock_whisper_model, mock_logger)
        return handler
    
    # ===== Audio Recording Tests =====
    
    @pytest.mark.audio
    @patch('sounddevice.InputStream')
    @patch('builtins.input')
    @patch('scipy.io.wavfile.write')
    def test_record_audio_success(self, mock_write, mock_input, mock_stream, audio_handler, sample_audio_data):
        """Test successful audio recording"""
        # Simulate user pressing Enter to start and stop
        mock_input.side_effect = ["", ""]  # Two Enter presses
        
        # Simulate audio data in buffer
        audio_handler.recording_buffer = [sample_audio_data[:8000], sample_audio_data[8000:]]
        
        # Mock the context manager
        mock_stream_instance = MagicMock()
        mock_stream.return_value.__enter__.return_value = mock_stream_instance
        mock_stream.return_value.__exit__.return_value = None
        
        result = audio_handler.record_audio()
        
        assert result == "temp_recording.wav"
        assert mock_write.called
        mock_stream.assert_called_once_with(
            samplerate=16000,
            channels=1,
            callback=pytest.Any(callable),
            dtype=np.float32
        )
    
    @patch('sounddevice.InputStream')
    @patch('builtins.input')
    def test_record_audio_no_data_retry(self, mock_input, mock_stream, audio_handler):
        """Test retry when no audio data is recorded"""
        # First attempt: no data, user chooses to retry
        # Second attempt: successful
        mock_input.side_effect = ["", "", "y", "", ""]  # Start, stop, retry yes, start, stop
        
        # First call: empty buffer, second call: with data
        audio_handler.recording_buffer = []
        
        with patch.object(audio_handler, 'record_audio', 
                         side_effect=[audio_handler.record_audio.__wrapped__(audio_handler, auto_retry=True),
                                    "temp_recording.wav"]):
            result = audio_handler.record_audio(auto_retry=True)
            assert result == "temp_recording.wav"
    
    @patch('sounddevice.InputStream')
    @patch('builtins.input')
    def test_record_audio_quality_validation(self, mock_input, mock_stream, audio_handler):
        """Test audio quality validation during recording"""
        # Simulate various problematic audio scenarios
        
        # Test 1: Silent audio
        silent_audio = np.zeros(16000, dtype=np.float32)
        audio_handler.recording_buffer = [silent_audio]
        mock_input.side_effect = ["", "", "n"]  # Start, stop, no retry
        
        with patch('scipy.io.wavfile.write'):
            with pytest.raises(ValueError):
                audio_handler.record_audio(auto_retry=False)
    
    def test_convert_to_int16(self, audio_handler):
        """Test float32 to int16 audio conversion"""
        test_cases = [
            # (input, expected_output)
            (np.array([0.0, 0.5, 1.0, -0.5, -1.0], dtype=np.float32),
             np.array([0, 16383, 32767, -16384, -32767], dtype=np.int16)),
            
            # Test clipping
            (np.array([1.5, -1.5], dtype=np.float32),
             np.array([32767, -32767], dtype=np.int16)),
            
            # Test small values
            (np.array([0.001, -0.001], dtype=np.float32),
             np.array([32, -32], dtype=np.int16)),
        ]
        
        for input_audio, expected_output in test_cases:
            result = audio_handler._convert_to_int16(input_audio)
            np.testing.assert_array_almost_equal(result, expected_output, decimal=0)
    
    @patch('scipy.io.wavfile.write')
    def test_save_audio_with_resource_manager(self, mock_write, audio_handler, sample_audio_data):
        """Test saving audio with resource manager"""
        mock_resource_manager = MagicMock()
        
        result = audio_handler._save_audio(sample_audio_data, mock_resource_manager)
        
        assert result == "temp_recording.wav"
        mock_write.assert_called_once()
        mock_resource_manager.add_temp_file.assert_called_once_with("temp_recording.wav")
    
    # ===== Transcription Tests =====
    
    def test_transcribe_audio_success(self, audio_handler, mock_whisper_model):
        """Test successful audio transcription"""
        # Whisper model is already mocked in fixture
        result = audio_handler.transcribe_audio("test_audio.wav")
        
        assert result == "This is a test transcription."
        mock_whisper_model.transcribe.assert_called_once_with(
            "test_audio.wav",
            language=None,
            fp16=False
        )
    
    def test_transcribe_audio_with_language(self, audio_handler, mock_whisper_model):
        """Test transcription with specific language"""
        result = audio_handler.transcribe_audio("test_audio.wav", language="en")
        
        mock_whisper_model.transcribe.assert_called_with(
            "test_audio.wav",
            language="en",
            fp16=False
        )
    
    def test_transcribe_audio_empty_result(self, audio_handler, mock_whisper_model):
        """Test handling of empty transcription"""
        mock_whisper_model.transcribe.return_value = {"text": "   ", "segments": []}
        
        result = audio_handler.transcribe_audio("test_audio.wav")
        
        assert result == "[No audible response detected]"
    
    def test_transcribe_audio_error(self, audio_handler, mock_whisper_model):
        """Test error handling during transcription"""
        mock_whisper_model.transcribe.side_effect = Exception("Transcription error")
        
        result = audio_handler.transcribe_audio("test_audio.wav")
        
        assert result == "[Transcription failed]"
        assert audio_handler.logger.error.called
    
    def test_transcribe_audio_file_not_found(self, audio_handler, mock_whisper_model):
        """Test handling of missing audio file"""
        mock_whisper_model.transcribe.side_effect = FileNotFoundError
        
        with pytest.raises(FileNotFoundError):
            audio_handler.transcribe_audio("nonexistent.wav")
    
    def test_whisper_lazy_loading(self, audio_handler):
        """Test that Whisper model is loaded lazily"""
        # Remove the pre-loaded model
        audio_handler._whisper_model = None
        
        with patch('whisper.load_model') as mock_load:
            mock_model = MagicMock()
            mock_load.return_value = mock_model
            
            # Access the property
            model = audio_handler.whisper_model
            
            assert model == mock_model
            mock_load.assert_called_once_with("base")
    
    # ===== Combined Recording and Transcription Tests =====
    
    @patch('sounddevice.InputStream')
    @patch('builtins.input')
    @patch('scipy.io.wavfile.write')
    def test_record_and_transcribe(self, mock_write, mock_input, mock_stream, 
                                  audio_handler, sample_audio_data, mock_whisper_model):
        """Test combined recording and transcription"""
        mock_input.side_effect = ["", ""]
        audio_handler.recording_buffer = [sample_audio_data]
        
        text, audio_file, duration = audio_handler.record_and_transcribe(
            prompt="Please answer the question"
        )
        
        assert text == "This is a test transcription."
        assert audio_file == "temp_recording.wav"
        assert duration > 0
    
    # ===== Audio Device Tests =====
    
    def test_get_audio_devices(self, audio_handler, mock_sounddevice):
        """Test getting available audio devices"""
        devices = audio_handler.get_audio_devices()
        
        assert len(devices) == 2
        assert 0 in devices
        assert devices[0]['name'] == 'Built-in Microphone'
        assert devices[0]['channels'] == 2
    
    def test_get_audio_devices_error(self, audio_handler):
        """Test error handling when querying audio devices"""
        with patch('sounddevice.query_devices', side_effect=Exception("Device error")):
            devices = audio_handler.get_audio_devices()
            
            assert devices == {}
            assert audio_handler.logger.error.called
    
    def test_set_audio_device(self, audio_handler):
        """Test setting specific audio device"""
        with patch('sounddevice.default') as mock_default:
            audio_handler.set_audio_device(1)
            
            assert mock_default.device == 1
            assert audio_handler.logger.info.called
    
    def test_set_audio_device_error(self, audio_handler):
        """Test error when setting invalid audio device"""
        with patch('sounddevice.default', property(lambda self: None)):
            with pytest.raises(Exception):
                audio_handler.set_audio_device(999)
    
    # ===== Audio Setup Test =====
    
    @patch('sounddevice.rec')
    @patch('sounddevice.wait')
    def test_test_audio_setup_success(self, mock_wait, mock_rec, audio_handler, capture_stdout):
        """Test audio setup testing - successful case"""
        # Simulate recorded audio with signal
        test_audio = np.array([[0.1], [0.2], [-0.1], [-0.2]])
        mock_rec.return_value = test_audio
        
        result = audio_handler.test_audio_setup()
        
        assert result is True
        assert "Audio setup is working correctly" in capture_stdout.getvalue()
    
    @patch('sounddevice.rec')
    @patch('sounddevice.wait')
    def test_test_audio_setup_no_signal(self, mock_wait, mock_rec, audio_handler, capture_stdout):
        """Test audio setup testing - no signal detected"""
        # Simulate silent audio
        test_audio = np.zeros((32000, 1))
        mock_rec.return_value = test_audio
        
        result = audio_handler.test_audio_setup()
        
        assert result is False
        assert "No audio detected" in capture_stdout.getvalue()
    
    # ===== Cleanup Tests =====
    
    def test_cleanup(self, audio_handler):
        """Test cleanup method"""
        audio_handler.recording_buffer = [np.array([1, 2, 3])]
        audio_handler.is_recording = True
        
        audio_handler.cleanup()
        
        assert audio_handler.recording_buffer == []
        assert audio_handler.is_recording is False
    
    # ===== Edge Cases =====
    
    @patch('sounddevice.InputStream')
    def test_recording_callback_with_status(self, mock_stream, audio_handler):
        """Test audio callback handling with status warnings"""
        # Get the callback function
        mock_stream_instance = MagicMock()
        
        # Capture the callback when InputStream is created
        callback_func = None
        def capture_callback(*args, **kwargs):
            nonlocal callback_func
            callback_func = kwargs.get('callback')
            return mock_stream_instance
            
        mock_stream.side_effect = capture_callback
        
        # Create a stream to capture the callback
        with patch('builtins.input', return_value=""):
            try:
                audio_handler.record_audio()
            except:
                pass  # We just need the callback
        
        # Test callback with status
        if callback_func:
            audio_handler.is_recording = True
            indata = np.array([[0.1], [0.2]])
            
            # Call with status warning
            callback_func(indata, 2, None, "Input overflow")
            
            assert audio_handler.logger.warning.called

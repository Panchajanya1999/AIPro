import edge_tts
import pygame
import asyncio
import os
import time

class EdgeTTSVoice:
    def __init__(self, voice="en-US-AriaNeural", rate="+10%", volume="+0%"):
        """
        Initialize EdgeTTS Voice wrapper
        
        Args:
            voice: Voice to use (default: en-US-AriaNeural)
                   Other options: en-US-JennyNeural, en-US-GuyNeural, en-US-ChristopherNeural
            rate: Speech rate (default: +10% for slightly faster speech)
            volume: Speech volume (default: +0%)
        """
        self.voice = voice
        self.rate = rate
        self.volume = volume
        self.temp_audio_file = "temp_edge_tts.mp3"
        
        # Initialize pygame mixer if not already initialized
        if not pygame.mixer.get_init():
            pygame.mixer.init()
    
    async def _generate_speech(self, text):
        """Async function to generate speech using EdgeTTS"""
        communicate = edge_tts.Communicate(
            text, 
            self.voice,
            rate=self.rate,
            volume=self.volume
        )
        await communicate.save(self.temp_audio_file)
    
    def speak(self, text):
        """
        Convert text to speech and play it
        This is the main function to call from your code
        
        Args:
            text: Text to convert to speech
        """
        # Run the async function
        asyncio.run(self._generate_speech(text))
        
        # Play the audio file
        pygame.mixer.music.load(self.temp_audio_file)
        pygame.mixer.music.play()
        
        # Wait for the audio to finish playing
        while pygame.mixer.music.get_busy():
            time.sleep(0.05)
        
        # Unload and remove the temporary file
        pygame.mixer.music.unload()
        os.remove(self.temp_audio_file)
    
    def list_voices(self):
        """List available voices for EdgeTTS"""
        import edge_tts.list_voices
        return asyncio.run(edge_tts.list_voices())
    
    def set_voice(self, voice):
        """Change the voice"""
        self.voice = voice
    
    def set_rate(self, rate):
        """Change the speech rate (e.g., '+20%', '-10%')"""
        self.rate = rate
    
    def set_volume(self, volume):
        """Change the speech volume (e.g., '+10%', '-5%')"""
        self.volume = volume

edge_tts_voice = EdgeTTSVoice()
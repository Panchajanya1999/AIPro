import edge_tts
import pygame
import asyncio
import os
import time
import logging
import warnings
import random

# Suppress specific warnings and errors from aiohttp and asyncio
logging.getLogger('aiohttp').setLevel(logging.ERROR)
logging.getLogger('asyncio').setLevel(logging.ERROR)
warnings.filterwarnings("ignore", category=RuntimeWarning, module="asyncio")

class MultiVoiceEdgeTTS:
    def __init__(self):
        """
        Initialize Multi-Voice EdgeTTS for panel interview simulation
        """
        # Define multiple interviewers with different personalities
        # Using only VALID voices that actually exist in EdgeTTS
        self.interviewers = {
            "lead": {
                "voice": "en-US-AriaNeural",
                "rate": "+0%",
                "volume": "+10%",
                "description": "Lead Interviewer"
            },
            "technical": {
                "voice": "en-US-JennyNeural", 
                "rate": "+5%",
                "volume": "+5%",
                "description": "Technical Interviewer"
            },
            "senior": {
                "voice": "en-US-AriaNeural",  # Using Aria with different settings
                "rate": "-5%",
                "volume": "+15%",
                "description": "Senior Interviewer"
            },
            "hr": {
                "voice": "en-US-JennyNeural",  # Using Jenny with different settings
                "rate": "+5%",
                "volume": "+0%",
                "description": "HR Representative"
            },
            "strict": {
                "voice": "en-US-AriaNeural",  # Using Aria with different settings
                "rate": "-10%",  # Slower for more gravitas
                "volume": "+20%",  # Louder for intimidation
                "description": "Strict Evaluator"
            }
        }
        
        self.temp_audio_file = "temp_edge_tts.mp3"
        self.current_speaker = "lead"
        
        # Initialize pygame mixer if not already initialized
        if not pygame.mixer.get_init():
            pygame.mixer.init()
    
    def select_speaker(self, text):
        """
        Select appropriate speaker based on context
        """
        text_lower = text.lower()
        
        # Pattern matching for different types of content
        if "follow-up" in text_lower:
            return "technical"
        elif any(word in text_lower for word in ["question", "tell me", "explain", "describe"]):
            # Main questions - rotate between lead, technical, and senior
            return random.choice(["lead", "technical", "senior"])
        elif any(word in text_lower for word in ["grade", "score", "performance", "overall"]):
            # Evaluation - use strict voice
            return "strict"
        elif any(word in text_lower for word in ["thank you", "welcome", "appreciate"]):
            # Friendly content - use HR voice
            return "hr"
        elif any(word in text_lower for word in ["clarify", "elaborate", "specific", "example"]):
            # Follow-up questions - use technical or senior
            return random.choice(["technical", "senior"])
        else:
            # Default - rotate between voices
            return random.choice(list(self.interviewers.keys()))
    
    async def _generate_speech(self, text, speaker_config):
        """Async function to generate speech using EdgeTTS with specific voice"""
        try:
            communicate = edge_tts.Communicate(
                text,  # Plain text, no SSML
                speaker_config["voice"],
                rate=speaker_config["rate"],
                volume=speaker_config["volume"]
            )
            await communicate.save(self.temp_audio_file)
        except Exception as e:
            # If this voice fails, try with default voice
            print(f"Error with {speaker_config['voice']}, trying default voice...")
            communicate = edge_tts.Communicate(
                text,
                "en-US-JennyNeural",  # Fallback to Jenny
                rate="+0%",
                volume="+0%"
            )
            await communicate.save(self.temp_audio_file)
    
    def speak(self, text, force_speaker=None):
        """
        Convert text to speech with appropriate voice selection
        
        Args:
            text: Text to convert to speech
            force_speaker: Optional - force a specific speaker
        """
        # Select speaker
        speaker = force_speaker or self.select_speaker(text)
        speaker_config = self.interviewers[speaker]
        
        # Occasionally announce speaker (for debugging/effect)
        if random.random() < 0.2:  # 20% chance
            print(f"[{speaker_config['description']}]")
        
        # Create a new event loop for this call
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            # Run the async function
            loop.run_until_complete(self._generate_speech(text, speaker_config))
            
            # Check if file was created
            if not os.path.exists(self.temp_audio_file):
                print(f"Warning: Audio file was not created for: {text[:50]}...")
                return
            
            # Play the audio file
            pygame.mixer.music.load(self.temp_audio_file)
            pygame.mixer.music.play()
            
            # Wait for the audio to finish playing
            while pygame.mixer.music.get_busy():
                time.sleep(0.05)
            
            # Unload and remove the temporary file
            pygame.mixer.music.unload()
            if os.path.exists(self.temp_audio_file):
                os.remove(self.temp_audio_file)
            
        except Exception as e:
            print(f"TTS skipped due to error: {type(e).__name__}")
            # Clean up if needed
            if os.path.exists(self.temp_audio_file):
                try:
                    os.remove(self.temp_audio_file)
                except:
                    pass
        finally:
            # Properly close the loop to suppress warnings
            try:
                pending = asyncio.all_tasks(loop)
                for task in pending:
                    task.cancel()
                loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            except:
                pass
            loop.close()
    
    def speak_with_emotion(self, text, emotion="neutral"):
        """
        Speak with specific emotion by selecting appropriate voice
        
        Emotions: neutral, serious, friendly, strict
        """
        emotion_map = {
            "neutral": "lead",
            "friendly": "hr",
            "serious": "technical",
            "strict": "strict",
            "calm": "senior"
        }
        
        speaker = emotion_map.get(emotion, "lead")
        self.speak(text, force_speaker=speaker)
    
    def panel_introduction(self):
        """
        Create an intimidating panel introduction with multiple voices
        """
        intros = [
            ("lead", "Good afternoon. We are the interview panel for today's session."),
            ("strict", "We have reviewed your resume and have prepared several technical questions."),
            ("technical", "Please ensure your responses are specific and detailed."),
            ("senior", "We value precision and clarity in your answers."),
            ("lead", "Let's begin with the first question.")
        ]
        
        for speaker, text in intros:
            try:
                self.speak(text, force_speaker=speaker)
                time.sleep(0.5)  # Pause between speakers for effect
            except Exception as e:
                print(f"Skipping intro line due to error")
                # Continue with next speaker even if one fails
                continue
    
    def set_interview_mode(self, mode="normal"):
        """
        Set interview mode to adjust overall tone
        
        Modes: friendly, normal, challenging, intimidating
        """
        if mode == "friendly":
            # Adjust all voices to be more friendly
            for config in self.interviewers.values():
                config["rate"] = "+5%"
                config["volume"] = "+0%"
        elif mode == "challenging":
            # Make voices more serious
            for config in self.interviewers.values():
                config["rate"] = "+10%"
                config["volume"] = "+10%"
        elif mode == "intimidating":
            # Make voices more stern and varied
            rates = ["-10%", "+15%", "+0%", "+20%", "-5%"]
            volumes = ["+15%", "+20%", "+10%", "+25%", "+15%"]
            
            for i, (key, config) in enumerate(self.interviewers.items()):
                config["rate"] = rates[i % len(rates)]
                config["volume"] = volumes[i % len(volumes)]

# Simple fallback voice class
class SimpleEdgeTTSVoice:
    """Fallback to simple single voice if multi-voice fails"""
    def __init__(self, voice="en-US-JennyNeural", rate="+10%", volume="+0%"):
        self.voice = voice
        self.rate = rate
        self.volume = volume
        self.temp_audio_file = "temp_edge_tts.mp3"
        
        if not pygame.mixer.get_init():
            pygame.mixer.init()
    
    async def _generate_speech(self, text):
        communicate = edge_tts.Communicate(text, self.voice, rate=self.rate, volume=self.volume)
        await communicate.save(self.temp_audio_file)
    
    def speak(self, text):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            loop.run_until_complete(self._generate_speech(text))
            
            if os.path.exists(self.temp_audio_file):
                pygame.mixer.music.load(self.temp_audio_file)
                pygame.mixer.music.play()
                
                while pygame.mixer.music.get_busy():
                    time.sleep(0.05)
                
                pygame.mixer.music.unload()
                os.remove(self.temp_audio_file)
        except Exception as e:
            print(f"TTS Error: {e}")
        finally:
            try:
                pending = asyncio.all_tasks(loop)
                for task in pending:
                    task.cancel()
                loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            except:
                pass
            loop.close()
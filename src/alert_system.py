import pygame
import threading
import time
import os
import numpy as np
from scipy.io.wavfile import write

class AlertSystem:
    """Handles audio alerts when drowsiness is detected"""
    
    def __init__(self):
        """Initialize the alert system"""
        
        print("🔊 Setting up alert system...")
        
        # Initialize pygame mixer for sound
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
            print("✅ Audio system initialized")
        except Exception as e:
            print(f"⚠️ Warning: Could not initialize audio system: {e}")
        
        self.playing = False
        self.sound_thread = None
        
        # Create alert sound file if it doesn't exist
        self.create_alert_sound()
    
    def create_alert_sound(self):
        """Create an alert sound file"""
        
        sound_path = "sounds/alert.wav"
        
        # Create sounds folder if it doesn't exist
        if not os.path.exists("sounds"):
            os.makedirs("sounds")
            print("📁 Created sounds folder")
        
        # Create alert sound if it doesn't exist
        if not os.path.exists(sound_path):
            try:
                print("🎵 Creating alert sound...")
                
                # Generate a simple beep sound
                sample_rate = 44100  # CD quality
                duration = 1.0       # 1 second
                frequency = 800      # 800 Hz tone
                
                # Create time array
                t = np.linspace(0, duration, int(sample_rate * duration))
                
                # Generate sine wave (beep sound)
                wave = 0.3 * np.sin(2 * np.pi * frequency * t)
                
                # Add some envelope to make it sound better
                envelope = np.exp(-t * 2)  # Fade out
                wave = wave * envelope
                
                # Convert to 16-bit integers
                wave_int = (wave * 32767).astype(np.int16)
                
                # Save as WAV file
                write(sound_path, sample_rate, wave_int)
                print(f"✅ Alert sound created: {sound_path}")
                
            except ImportError:
                print("⚠️ Warning: scipy not available, using system beep")
                self.use_system_beep = True
            except Exception as e:
                print(f"⚠️ Warning: Could not create sound file: {e}")
                self.use_system_beep = True
        
        # Try to load the sound
        try:
            if os.path.exists(sound_path):
                self.alert_sound = pygame.mixer.Sound(sound_path)
                self.use_system_beep = False
                print("✅ Alert sound loaded")
            else:
                self.use_system_beep = True
        except Exception as e:
            print(f"⚠️ Warning: Could not load sound file: {e}")
            self.use_system_beep = True
    
    def play_alert(self):
        """Play alert sound (non-blocking)"""
        
        if not self.playing:
            self.playing = True
            # Start alert in separate thread so it doesn't block detection
            self.sound_thread = threading.Thread(target=self._play_alert_loop, daemon=True)
            self.sound_thread.start()
            print("🔊 Alert sound started")
    
    def _play_alert_loop(self):
        """Play alert sound multiple times"""
        
        try:
            for i in range(3):  # Play 3 times
                if not self.playing:  # Stop if requested
                    break
                
                if hasattr(self, 'use_system_beep') and self.use_system_beep:
                    # Fallback to system beep (Windows only)
                    try:
                        import winsound
                        winsound.Beep(800, 500)  # 800Hz for 500ms
                    except ImportError:
                        print("🚨 DROWSINESS ALERT! 🚨")  # Text alert as last resort
                else:
                    # Play the sound file
                    try:
                        if hasattr(self, 'alert_sound'):
                            self.alert_sound.play()
                            pygame.time.wait(1000)  # Wait 1 second
                    except Exception as e:
                        print(f"🚨 DROWSINESS ALERT! (Sound error: {e}) 🚨")
                
                if i < 2:  # Don't wait after the last beep
                    time.sleep(0.5)  # Short pause between beeps
                    
        except Exception as e:
            print(f"⚠️ Alert system error: {e}")
            
        finally:
            self.playing = False
    
    def stop(self):
        """Stop the alert system"""
        
        print("🔇 Stopping alert system...")
        self.playing = False
        
        # Wait for sound thread to finish
        if self.sound_thread and self.sound_thread.is_alive():
            self.sound_thread.join(timeout=2.0)
        
        # Quit pygame mixer
        try:
            pygame.mixer.quit()
        except Exception:
            pass
        
        print("✅ Alert system stopped")

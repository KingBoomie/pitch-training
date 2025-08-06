"""
Audio core for Voice Trainer - handles synthesis, recording, and pitch detection.
Combines audio input/output with real-time processing.
"""

import numpy as np
import sounddevice as sd
from scipy.signal import butter, filtfilt, sawtooth, lfilter, lfilter_zi
from typing import Optional, Callable, Tuple
import threading
import time
from collections import deque

from config import config


class AudioCore:
    """Core audio engine for simultaneous synthesis and pitch detection."""
    
    def __init__(self):
        """Initialize audio core."""
        self.sample_rate = config.get("sample_rate", 44100)
        self.block_size = config.get("block_size", 1024)
        
        # Audio state
        self.is_running = False
        self.stream: Optional[sd.Stream] = None
        
        # Synthesis state
        self.drone_enabled = False
        self.drone_frequency = 440.0  # A4
        self.synthesis_volume = 0.5
        self.phase = 0.0  # For continuous tone generation
        self._filter_state = None  # For real-time filtering
        self._current_filter_freq = 0.0  # Track filter frequency
        self._filter_state = None  # For real-time filtering
        self._current_filter_freq = 0.0  # Track filter frequency
        
        # Recording and analysis
        self.input_buffer = deque(maxlen=8192)  # Keep last ~0.2 seconds
        self.detected_frequency = 0.0
        self.detection_confidence = 0.0
        
        # Callbacks
        self.frequency_callback: Optional[Callable[[float, float], None]] = None
        self.audio_data_callback: Optional[Callable[[np.ndarray], None]] = None
        
        # Performance monitoring
        self.processing_time = 0.0
        self.last_update_time = time.time()
    
    def set_frequency_callback(self, callback: Callable[[float, float], None]) -> None:
        """Set callback for frequency detection updates."""
        self.frequency_callback = callback
    
    def set_audio_data_callback(self, callback: Callable[[np.ndarray], None]) -> None:
        """Set callback for raw audio data updates."""
        self.audio_data_callback = callback
    
    def list_audio_devices(self) -> dict:
        """List available audio devices."""
        try:
            devices = sd.query_devices()
            return {
                "devices": devices,
                "default_input": sd.default.device[0],
                "default_output": sd.default.device[1],
            }
        except Exception as e:
            return {"error": str(e)}
    
    def _create_lowpass_filter(self, cutoff_freq: float, fs: float, order: int = 4):
        """Create a Butterworth low-pass filter."""
        nyquist = fs / 2
        normalized_cutoff = cutoff_freq / nyquist
        # Ensure cutoff is within valid range
        normalized_cutoff = min(max(normalized_cutoff, 0.01), 0.99)
        return butter(order, normalized_cutoff, btype='low')
    
    def _generate_saw_wave(self, frequency: float, num_samples: int) -> np.ndarray:
        """Generate saw wave with simple anti-aliasing."""
        # Generate time array starting from current phase
        t = np.arange(num_samples) / self.sample_rate
        
        # Calculate phase values for this buffer
        phase_values = 2 * np.pi * frequency * (t + self.phase)
        
        # Generate sawtooth wave
        saw_wave = sawtooth(phase_values)
        
        # Simple anti-aliasing: just attenuate high frequencies
        # This is much simpler than filtering and avoids discontinuities
        filtered_wave = saw_wave * 0.8  # Reduce amplitude to prevent harsh sound
        
        # Update phase for next buffer (maintain continuity)
        self.phase += (num_samples / self.sample_rate)
        # Keep phase in reasonable range without creating discontinuities
        if self.phase > 1000:  # Prevent phase from growing too large
            # Use continuous modulo to avoid clicks
            cycles = self.phase * frequency
            self.phase = (cycles % 1.0) / frequency
        
        return filtered_wave * self.synthesis_volume
    
    def _generate_sine_wave(self, frequency: float, num_samples: int) -> np.ndarray:
        """Generate clean sine wave as fallback option."""
        # Generate time array starting from current phase
        t = np.arange(num_samples) / self.sample_rate
        
        # Calculate phase values for this buffer
        phase_values = 2 * np.pi * frequency * (t + self.phase)
        
        # Generate sine wave (always clean)
        sine_wave = np.sin(phase_values)
        
        # Update phase for next buffer
        self.phase += (num_samples / self.sample_rate)
        if self.phase > 1000:
            cycles = self.phase * frequency  
            self.phase = (cycles % 1.0) / frequency
        
        return sine_wave * self.synthesis_volume
    
    def _generate_voice_like_wave(self, frequency: float, num_samples: int) -> np.ndarray:
        """Generate human voice-like wave with overtones."""
        # Generate time array starting from current phase
        t = np.arange(num_samples) / self.sample_rate
        
        # Calculate phase values for this buffer
        phase_values = 2 * np.pi * frequency * (t + self.phase)
        
        # Start with fundamental frequency (sine wave)
        wave = np.sin(phase_values)
        
        # Add harmonics with decreasing amplitude (human voice characteristics)
        # Second harmonic (octave) - strong in human voice
        wave += 0.4 * np.sin(2 * phase_values)
        
        # Third harmonic - present but weaker
        wave += 0.25 * np.sin(3 * phase_values)
        
        # Fourth harmonic - even weaker
        wave += 0.15 * np.sin(4 * phase_values)
        
        # Fifth harmonic - very subtle
        wave += 0.1 * np.sin(5 * phase_values)
        
        # Normalize to prevent clipping
        wave = wave / 2.0  # Reduce overall amplitude
        
        # Update phase for next buffer
        self.phase += (num_samples / self.sample_rate)
        if self.phase > 1000:
            cycles = self.phase * frequency  
            self.phase = (cycles % 1.0) / frequency
        
        return wave * self.synthesis_volume
    
    def _detect_pitch_autocorrelation(self, audio_data: np.ndarray) -> Tuple[float, float]:
        """Detect pitch using autocorrelation method."""
        try:
            # Ensure we have enough data
            if len(audio_data) < 1024:
                return 0.0, 0.0
            
            # Apply window to reduce edge effects
            windowed = audio_data * np.hanning(len(audio_data))
            
            # Calculate autocorrelation
            autocorr = np.correlate(windowed, windowed, mode='full')
            autocorr = autocorr[len(autocorr)//2:]
            
            # Find frequency range of interest (80Hz to 800Hz)
            min_period = int(self.sample_rate / 800)  # Max frequency
            max_period = int(self.sample_rate / 80)   # Min frequency
            
            if max_period >= len(autocorr):
                return 0.0, 0.0
            
            # Find peak in autocorrelation within frequency range
            search_range = autocorr[min_period:min(max_period, len(autocorr))]
            
            if len(search_range) == 0:
                return 0.0, 0.0
            
            peak_index = np.argmax(search_range)
            period = peak_index + min_period
            
            # Calculate frequency and confidence
            frequency = self.sample_rate / period if period > 0 else 0.0
            
            # Confidence based on peak strength
            if len(autocorr) > 0:
                max_peak = search_range[peak_index]
                avg_level = np.mean(np.abs(autocorr[:min_period]))
                confidence = max_peak / (avg_level + 1e-10)
                confidence = min(confidence / 10.0, 1.0)  # Normalize roughly
            else:
                confidence = 0.0
            
            return frequency, confidence
            
        except Exception:
            return 0.0, 0.0
    
    def _audio_callback(self, indata: np.ndarray, outdata: np.ndarray, 
                       frames: int, time_info, status) -> None:
        """Audio callback for real-time processing."""
        start_time = time.time()
        
        try:
            # Handle any status issues
            if status:
                print(f"Audio callback status: {status}")
            
            # Process input (microphone data)
            if indata is not None and len(indata) > 0:
                # Convert to mono if stereo
                if indata.ndim > 1:
                    audio_input = np.mean(indata, axis=1)
                else:
                    audio_input = indata.flatten()
                
                # Check if we're getting real input
                input_level = np.max(np.abs(audio_input))
                
                # Add to input buffer for analysis
                self.input_buffer.extend(audio_input)
                
                # Detect pitch from input
                if len(self.input_buffer) >= 2048:
                    buffer_array = np.array(list(self.input_buffer))
                    freq, conf = self._detect_pitch_autocorrelation(buffer_array[-2048:])
                    self.detected_frequency = freq
                    self.detection_confidence = conf
                    
                    # Call frequency callback if set
                    if self.frequency_callback:
                        self.frequency_callback(freq, conf)
                
                # Call audio data callback if set
                if self.audio_data_callback:
                    self.audio_data_callback(audio_input)
            
            # Generate output (synthesis)
            if outdata is not None:
                if self.drone_enabled and self.drone_frequency > 0:
                    # Choose synthesis method
                    synthesis_mode = config.get("synthesis_mode", "voice")
                    
                    if synthesis_mode == "saw":
                        synthesized = self._generate_saw_wave(self.drone_frequency, frames)
                    elif synthesis_mode == "voice":
                        synthesized = self._generate_voice_like_wave(self.drone_frequency, frames)
                    else:  # Default to sine for cleanest sound
                        synthesized = self._generate_sine_wave(self.drone_frequency, frames)
                    
                    # Ensure we don't clip
                    synthesized = np.clip(synthesized, -0.8, 0.8)
                    
                    # Handle stereo output
                    if outdata.ndim > 1:
                        outdata[:, 0] = synthesized
                        outdata[:, 1] = synthesized
                    else:
                        outdata[:] = synthesized
                else:
                    # Silence
                    outdata.fill(0)
        
        except Exception as e:
            # In case of any error, output silence and print error
            print(f"Audio callback error: {e}")
            if outdata is not None:
                outdata.fill(0)
        
        # Update performance monitoring
        self.processing_time = time.time() - start_time
        self.last_update_time = time.time()
    
    def start_audio(self, input_device=None, output_device=None) -> bool:
        """Start audio stream with robust fallback options."""
        try:
            if self.is_running:
                self.stop_audio()
            
            # Configure devices
            device_config = [input_device, output_device]
            if input_device is None:
                device_config[0] = config.get("input_device")
            if output_device is None:
                device_config[1] = config.get("output_device")
            
            # Try different configurations in order of preference
            # Based on diagnostics: larger buffer sizes work better
            configurations = [
                # (block_size, latency, description)
                (2048, 0.1, 'large buffer + high latency'),
                (4096, 0.1, 'very large buffer + high latency'),
                (2048, 0.05, 'large buffer + low latency'),
                (1024, 0.1, 'medium buffer + high latency'),
                (2048, None, 'large buffer + default latency'),
                (1024, None, 'medium buffer + default latency'),
            ]
            
            for block_size, latency, description in configurations:
                try:
                    print(f"Trying audio config: {description}")
                    
                    stream_kwargs = {
                        'samplerate': self.sample_rate,
                        'blocksize': block_size,
                        'device': device_config,
                        'channels': [1, 2],  # Mono input, stereo output
                        'callback': self._audio_callback,
                        'dtype': np.float32
                    }
                    
                    # Add latency if specified
                    if latency:
                        stream_kwargs['latency'] = latency
                    
                    self.stream = sd.Stream(**stream_kwargs)
                    self.stream.start()
                    self.is_running = True
                    
                    # Update the actual block size being used
                    self.block_size = block_size
                    
                    print(f"✅ Audio started successfully: {description}")
                    return True
                    
                except Exception as e:
                    print(f"❌ Failed {description}: {e}")
                    if self.stream:
                        try:
                            self.stream.close()
                        except:
                            pass
                        self.stream = None
                    continue
            
            print("❌ All audio configurations failed")
            return False
            
        except Exception as e:
            print(f"❌ Error starting audio: {e}")
            return False
    
    def stop_audio(self) -> None:
        """Stop audio stream."""
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        self.is_running = False
    
    def set_drone_frequency(self, frequency: float) -> None:
        """Set the frequency for drone mode."""
        self.drone_frequency = frequency
        self.phase = 0.0  # Reset phase for new frequency
        self._filter_state = None  # Reset filter state
        self._current_filter_freq = 0.0
    
    def enable_drone(self, enabled: bool = True) -> None:
        """Enable or disable drone mode."""
        self.drone_enabled = enabled
        if not enabled:
            self.phase = 0.0
            self._filter_state = None
    
    def set_volume(self, volume: float) -> None:
        """Set synthesis volume (0.0 to 1.0)."""
        self.synthesis_volume = max(0.0, min(1.0, volume))
    
    def get_detected_frequency(self) -> Tuple[float, float]:
        """Get latest detected frequency and confidence."""
        return self.detected_frequency, self.detection_confidence
    
    def get_performance_info(self) -> dict:
        """Get performance monitoring information."""
        return {
            "processing_time_ms": self.processing_time * 1000,
            "is_running": self.is_running,
            "buffer_size": len(self.input_buffer),
            "last_update": self.last_update_time,
            "detected_frequency": self.detected_frequency,
            "detection_confidence": self.detection_confidence,
        }
    
    def get_input_level(self) -> float:
        """Get current input level for monitoring."""
        if len(self.input_buffer) > 0:
            recent_data = list(self.input_buffer)[-1024:]  # Last 1024 samples
            return float(np.max(np.abs(recent_data)))
        return 0.0

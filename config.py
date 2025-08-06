"""
Configuration management for Voice Trainer application.
Simple configuration system for MVP.
"""

import json
import os
from typing import Dict, Any, Optional


class Config:
    """Simple configuration management for voice trainer."""
    
    DEFAULT_CONFIG = {
        # Audio settings
        "sample_rate": 44100,
        "block_size": 2048,  # Increased from 1024 based on diagnostics
        "audio_device": None,  # Auto-select
        "input_device": None,  # Auto-select
        "output_device": None,  # Auto-select
        "synthesis_mode": "voice",  # "sine", "saw", or "voice" - voice has overtones
        
        # User preferences
        "default_octave": 3,  # C3 octave (more comfortable for voice)
        "octave_range_min": 2,  # Allow down to C2
        "octave_range_max": 4,  # Allow up to C4 (middle C)
        "volume_level": 0.5,  # 0.0 to 1.0
        "drone_enabled": False,
        
        # Training settings
        "accuracy_threshold_cents": 30,  # ±30 cents for "accurate" (more forgiving)
        "pitch_detection_tolerance": 0.15,  # Allow 15% frequency variation
        "hold_time_seconds": 3.0,  # Time to hold note for accuracy
        
        # Visual settings
        "update_rate_fps": 30,
        "frequency_range_low": 80,   # Hz
        "frequency_range_high": 800,  # Hz
        "fft_size": 2048,
        
        # Window settings
        "window_width": 800,
        "window_height": 600,
    }
    
    def __init__(self, config_file: str = "voice_trainer_config.json"):
        """Initialize configuration."""
        self.config_file = config_file
        self.config: Dict[str, Any] = self.DEFAULT_CONFIG.copy()
        self.load()
    
    def load(self) -> None:
        """Load configuration from file."""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    saved_config = json.load(f)
                    # Update only valid keys from saved config
                    for key, value in saved_config.items():
                        if key in self.DEFAULT_CONFIG:
                            self.config[key] = value
            except (json.JSONDecodeError, FileNotFoundError, PermissionError):
                # If config file is corrupted or inaccessible, use defaults
                pass
    
    def save(self) -> None:
        """Save configuration to file."""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=2)
        except (PermissionError, OSError):
            # If we can't save, that's okay for MVP
            pass
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value."""
        return self.config.get(key, default)
    
    def set(self, key: str, value: Any) -> None:
        """Set configuration value."""
        # Allow setting any key, but only save valid ones
        self.config[key] = value
        if key in self.DEFAULT_CONFIG:
            self.save()
    
    def get_audio_config(self) -> Dict[str, Any]:
        """Get audio-related configuration."""
        return {
            "sample_rate": self.get("sample_rate"),
            "block_size": self.get("block_size"),
            "audio_device": self.get("audio_device"),
            "input_device": self.get("input_device"), 
            "output_device": self.get("output_device"),
        }
    
    def get_visual_config(self) -> Dict[str, Any]:
        """Get visual-related configuration."""
        return {
            "update_rate_fps": self.get("update_rate_fps"),
            "frequency_range_low": self.get("frequency_range_low"),
            "frequency_range_high": self.get("frequency_range_high"),
            "fft_size": self.get("fft_size"),
            "window_width": self.get("window_width"),
            "window_height": self.get("window_height"),
        }
    
    def get_training_config(self) -> Dict[str, Any]:
        """Get training-related configuration."""
        return {
            "default_octave": self.get("default_octave"),
            "accuracy_threshold_cents": self.get("accuracy_threshold_cents"),
            "hold_time_seconds": self.get("hold_time_seconds"),
            "volume_level": self.get("volume_level"),
            "drone_enabled": self.get("drone_enabled"),
        }


# Global config instance
config = Config()

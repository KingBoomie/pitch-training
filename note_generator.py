"""
Smart note generation with music theory for Voice Trainer.
Handles frequency calculations and note selection.
"""

import random
import math
from typing import List, Tuple, Optional
from enum import Enum

from config import config


class NoteMode(Enum):
    """Different modes for note generation."""
    CHROMATIC = "chromatic"  # All 12 notes
    MAJOR_SCALE = "major"    # Major scale only (future)
    PENTATONIC = "pentatonic"  # Pentatonic scale (future)


class NoteGenerator:
    """Generates musical notes with proper frequency calculations."""
    
    # Note names in chromatic order
    NOTE_NAMES = [
        "C", "C#", "D", "D#", "E", "F", 
        "F#", "G", "G#", "A", "A#", "B"
    ]
    
    # A4 = 440 Hz reference
    A4_FREQUENCY = 440.0
    A4_NOTE_NUMBER = 69  # MIDI note number for A4
    
    def __init__(self, mode: NoteMode = NoteMode.CHROMATIC):
        """Initialize note generator."""
        self.mode = mode
        self.current_octave = config.get("default_octave", 3)  # Use config default
        self.min_octave = config.get("octave_range_min", 2)
        self.max_octave = config.get("octave_range_max", 4)
        self.current_note: Optional[Tuple[str, float]] = None
    
    def frequency_to_note_number(self, frequency: float) -> float:
        """Convert frequency to MIDI note number (can be fractional)."""
        return 69 + 12 * math.log2(frequency / self.A4_FREQUENCY)
    
    def note_number_to_frequency(self, note_number: float) -> float:
        """Convert MIDI note number to frequency."""
        return self.A4_FREQUENCY * (2 ** ((note_number - 69) / 12))
    
    def get_note_name(self, note_number: int) -> str:
        """Get note name from MIDI note number."""
        octave = (note_number // 12) - 1
        note_index = note_number % 12
        return f"{self.NOTE_NAMES[note_index]}{octave}"
    
    def get_frequency_for_note(self, note_name: str, octave: int) -> float:
        """Get frequency for a specific note and octave."""
        if note_name not in self.NOTE_NAMES:
            raise ValueError(f"Invalid note name: {note_name}")
        
        note_index = self.NOTE_NAMES.index(note_name)
        # Calculate MIDI note number: octave * 12 + note_index + 12
        # (The +12 is because MIDI octave -1 starts at note 0)
        midi_note = (octave + 1) * 12 + note_index
        return self.note_number_to_frequency(midi_note)
    
    def get_octave_notes(self, octave: int) -> List[Tuple[str, float]]:
        """Get all notes in a specific octave with their frequencies."""
        notes = []
        for note_name in self.NOTE_NAMES:
            frequency = self.get_frequency_for_note(note_name, octave)
            notes.append((f"{note_name}{octave}", frequency))
        return notes
    
    def set_octave(self, octave: int) -> None:
        """Set the current octave for note generation."""
        if octave < 0 or octave > 8:
            raise ValueError("Octave must be between 0 and 8")
        self.current_octave = octave
    
    def generate_random_note(self, octave: Optional[int] = None) -> Tuple[str, float]:
        """Generate a random note in the specified or current octave."""
        target_octave = octave if octave is not None else self.current_octave
        
        # Ensure octave is within our configured range
        target_octave = max(self.min_octave, min(self.max_octave, target_octave))
        
        if self.mode == NoteMode.CHROMATIC:
            # All 12 chromatic notes
            note_name = random.choice(self.NOTE_NAMES)
        else:
            # For future modes (major scale, pentatonic, etc.)
            note_name = random.choice(self.NOTE_NAMES)
        
        frequency = self.get_frequency_for_note(note_name, target_octave)
        full_note_name = f"{note_name}{target_octave}"
        
        self.current_note = (full_note_name, frequency)
        return self.current_note
    
    def get_current_note(self) -> Optional[Tuple[str, float]]:
        """Get the currently selected note."""
        return self.current_note
    
    def get_note_info(self, frequency: float) -> dict:
        """Get detailed information about a frequency."""
        note_number = self.frequency_to_note_number(frequency)
        nearest_note_number = round(note_number)
        nearest_frequency = self.note_number_to_frequency(nearest_note_number)
        
        # Calculate cents difference
        cents_off = 1200 * math.log2(frequency / nearest_frequency)
        
        note_name = self.get_note_name(nearest_note_number)
        
        return {
            "frequency": frequency,
            "note_name": note_name,
            "nearest_frequency": nearest_frequency,
            "cents_off": cents_off,
            "note_number": note_number,
            "nearest_note_number": nearest_note_number,
        }
    
    def is_note_accurate(self, detected_frequency: float, 
                        target_frequency: float, 
                        threshold_cents: Optional[float] = None) -> bool:
        """Check if detected frequency is within threshold of target."""
        if detected_frequency <= 0 or target_frequency <= 0:
            return False
        
        cents_threshold = threshold_cents if threshold_cents is not None else config.get("accuracy_threshold_cents", 30.0)
        
        # Also check percentage-based tolerance for wider range
        tolerance = config.get("pitch_detection_tolerance", 0.15)
        freq_ratio = detected_frequency / target_frequency
        
        # Accept if within percentage tolerance OR within cents threshold
        within_percentage = abs(freq_ratio - 1.0) <= tolerance
        
        cents_off = abs(1200 * math.log2(freq_ratio))
        within_cents = cents_off <= cents_threshold
        
        return within_percentage or within_cents
    
    def get_accuracy_color(self, detected_frequency: float,
                          target_frequency: float) -> str:
        """Get color code for accuracy visualization."""
        if detected_frequency <= 0 or target_frequency <= 0:
            return "red"
        
        cents_off = abs(1200 * math.log2(detected_frequency / target_frequency))
        
        if cents_off <= 20:
            return "green"  # Very accurate
        elif cents_off <= 50:
            return "yellow"  # Somewhat accurate
        else:
            return "red"    # Inaccurate


# Convenience functions for common octaves
def get_c3_notes() -> List[Tuple[str, float]]:
    """Get all notes in octave 3 (lower range)."""
    generator = NoteGenerator()
    return generator.get_octave_notes(3)


def get_c4_notes() -> List[Tuple[str, float]]:
    """Get all notes in octave 4 (middle range)."""
    generator = NoteGenerator()
    return generator.get_octave_notes(4)


def get_c5_notes() -> List[Tuple[str, float]]:
    """Get all notes in octave 5 (higher range)."""
    generator = NoteGenerator()
    return generator.get_octave_notes(5)

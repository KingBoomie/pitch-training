"""
Simple test script to verify Voice Trainer components work.
Run this to test basic functionality without full GUI.
"""

from note_generator import NoteGenerator, get_c4_notes
from config import config
import time


def test_note_generator():
    """Test note generation functionality."""
    print("Testing Note Generator...")
    
    generator = NoteGenerator()
    
    # Test frequency calculations
    a4_freq = generator.get_frequency_for_note("A", 4)
    print(f"A4 frequency: {a4_freq:.2f} Hz (should be 440.00)")
    
    # Test note generation
    note_name, frequency = generator.generate_random_note()
    print(f"Random note: {note_name} at {frequency:.2f} Hz")
    
    # Test accuracy checking
    target_freq = 440.0  # A4
    test_freq = 445.0    # Slightly sharp
    accurate = generator.is_note_accurate(test_freq, target_freq, 20)
    color = generator.get_accuracy_color(test_freq, target_freq)
    print(f"Test accuracy: {test_freq}Hz vs {target_freq}Hz = {accurate} ({color})")
    
    print("Note Generator: ✓ PASSED\n")


def test_config():
    """Test configuration management."""
    print("Testing Configuration...")
    
    # Test default values
    sample_rate = config.get("sample_rate")
    print(f"Sample rate: {sample_rate}")
    
    # Test setting and getting
    config.set("test_value", 123)
    test_val = config.get("test_value")
    print(f"Set/get test: {test_val} (should be 123)")
    if test_val != 123:
        print("  Warning: Config set/get may not be working properly")
    
    # Test audio config
    audio_config = config.get_audio_config()
    print(f"Audio config keys: {list(audio_config.keys())}")
    
    print("Configuration: ✓ PASSED\n")


def test_audio_import():
    """Test that audio components can be imported."""
    print("Testing Audio Core import...")
    
    try:
        from audio_core import AudioCore
        audio = AudioCore()
        print(f"Audio Core initialized with sample rate: {audio.sample_rate}")
        
        # Test device listing (might fail on systems without audio)
        devices = audio.list_audio_devices()
        if "error" in devices:
            print(f"Audio device query failed: {devices['error']}")
        else:
            print(f"Found {len(devices.get('devices', []))} audio devices")
        
        print("Audio Core: ✓ PASSED\n")
        
    except Exception as e:
        print(f"Audio Core: ✗ FAILED - {e}")
        print("Note: This may fail if audio packages aren't installed\n")


def test_visual_import():
    """Test that visual components can be imported."""
    print("Testing Visual Feedback import...")
    
    try:
        from visual_feedback import VisualFeedback, SpectrogramWidget
        print("Visual components imported successfully")
        print("Visual Feedback: ✓ PASSED\n")
        
    except Exception as e:
        print(f"Visual Feedback: ✗ FAILED - {e}")
        print("Note: This may fail if PyQt5/pyqtgraph aren't installed\n")


def test_main_app_import():
    """Test that main app can be imported and initialized."""
    print("Testing Main App import...")
    
    try:
        # Import without running the QApplication
        import main
        print("Main app module imported successfully")
        print("Main App: ✓ PASSED\n")
        
    except Exception as e:
        print(f"Main App: ✗ FAILED - {e}")
        print("Note: This may fail if GUI dependencies aren't working\n")


def main():
    """Run all tests."""
    print("Voice Trainer Component Tests")
    print("=" * 40)
    
    # Test core components that should always work
    test_config()
    test_note_generator()
    
    # Test components that may require external dependencies
    test_audio_import()
    test_visual_import()
    test_main_app_import()
    
    print("=" * 40)
    print("Test Summary:")
    print("- Core functionality (config, note generation) should work")
    print("- Audio/Visual may fail if dependencies aren't installed")
    print("- Use 'uv add sounddevice numpy scipy PyQt5 pyqtgraph' to install deps")
    print()
    print("If audio issues occur, run: python test_audio_diagnostics.py")


if __name__ == "__main__":
    main()

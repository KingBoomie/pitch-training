"""
Voice Trainer - Main Application
Real-time pitch training tool with simultaneous audio playback and visual feedback.
"""

import sys
import time
from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget
from PyQt5.QtCore import QTimer, Qt, pyqtSignal, QObject
from PyQt5.QtGui import QIcon, QCloseEvent

from audio_core import AudioCore
from visual_feedback import VisualFeedback
from note_generator import NoteGenerator
from config import config


class AudioSignals(QObject):
    """Signals for thread-safe communication from audio thread to GUI."""
    frequency_detected = pyqtSignal(float, float)  # frequency, confidence
    audio_data_received = pyqtSignal(object)  # audio data array


class VoiceTrainer(QMainWindow):
    """Main application window for Voice Trainer."""
    
    def __init__(self):
        super().__init__()
        self.audio_signals = AudioSignals()
        self.setup_components()
        self.setup_ui()
        self.setup_connections()
        self.setup_training_state()
        
    def setup_components(self):
        """Initialize core components."""
        self.audio_core = AudioCore()
        self.note_generator = NoteGenerator()
        self.visual_feedback = VisualFeedback()
        
    def setup_ui(self):
        """Set up the main window UI."""
        self.setWindowTitle("Voice Trainer")
        
        # Set window size from config
        width = config.get("window_width", 800)
        height = config.get("window_height", 600)
        self.resize(width, height)
        
        # Set central widget
        self.setCentralWidget(self.visual_feedback)
        
        # Center window on screen
        self.center_window()
        
    def center_window(self):
        """Center the window on screen."""
        screen = QApplication.desktop()
        if screen:
            screen_geometry = screen.screenGeometry()
            window = self.geometry()
            x = (screen_geometry.width() - window.width()) // 2
            y = (screen_geometry.height() - window.height()) // 2
            self.move(x, y)
    
    def setup_connections(self):
        """Set up connections between components."""
        # Audio callbacks - use signals for thread safety
        self.audio_core.set_frequency_callback(self.audio_signals.frequency_detected.emit)
        self.audio_core.set_audio_data_callback(self.audio_signals.audio_data_received.emit)
        
        # Connect signals to slots (thread-safe)
        self.audio_signals.frequency_detected.connect(self.on_frequency_detected)
        self.audio_signals.audio_data_received.connect(self.on_audio_data)
        
        # UI callbacks
        self.visual_feedback.control_panel.set_octave_callback(self.on_octave_changed)
        self.visual_feedback.control_panel.set_new_note_callback(self.on_new_note_requested)
        self.visual_feedback.control_panel.set_drone_callback(self.on_drone_toggle)
        
    def setup_training_state(self):
        """Initialize training state."""
        # Training state
        self.current_note_name = ""
        self.current_frequency = 0.0
        self.accuracy_start_time = None
        self.hold_time_required = config.get("hold_time_seconds", 3.0)
        self.accuracy_threshold = config.get("accuracy_threshold_cents", 30)
        
        # Set initial octave and generate first note
        initial_octave = config.get("default_octave", 4)
        self.note_generator.set_octave(initial_octave)
        self.generate_new_note()
        
        # Start audio
        print("Starting audio system...")
        if not self.audio_core.start_audio():
            self.visual_feedback.update_status("Audio Error: Check devices")
            print("Audio failed to start. Run test_audio_diagnostics.py for help.")
        else:
            self.visual_feedback.update_status("Ready - Sing the target note")
            print("Audio system started successfully")
            
        # Set up audio monitoring timer for debugging
        self.debug_timer = QTimer()
        self.debug_timer.timeout.connect(self.debug_audio_status)
        self.debug_timer.start(2000)  # Check every 2 seconds
        
        # Set up new note generation timer
        self.new_note_timer = QTimer()
        self.new_note_timer.setSingleShot(True)
        self.new_note_timer.timeout.connect(self.generate_new_note)
    
    def on_frequency_detected(self, frequency: float, confidence: float):
        """Handle detected frequency from audio core."""
        if frequency > 0 and confidence > 0.1:
            # Update visual feedback
            self.visual_feedback.set_detected_frequency(frequency, confidence)
            
            # Check accuracy if we have a target
            if self.current_frequency > 0:
                is_accurate = self.note_generator.is_note_accurate(
                    frequency, self.current_frequency, self.accuracy_threshold
                )
                
                # Get accuracy color
                color = self.note_generator.get_accuracy_color(frequency, self.current_frequency)
                
                # Calculate accuracy percentage (rough estimate)
                if frequency > 0 and self.current_frequency > 0:
                    cents_off = abs(1200 * (frequency / self.current_frequency - 1))
                    accuracy_percent = max(0, 100 - cents_off * 2)  # Rough mapping
                else:
                    accuracy_percent = 0
                
                self.visual_feedback.set_accuracy(color, accuracy_percent)
                
                # Handle accuracy timing
                current_time = time.time()
                if is_accurate:
                    if self.accuracy_start_time is None:
                        self.accuracy_start_time = current_time
                        self.visual_feedback.update_status("Hold steady...")
                    
                    # Calculate hold time
                    hold_time = current_time - self.accuracy_start_time
                    self.visual_feedback.update_timer(hold_time)
                    
                    # Check if held long enough
                    if hold_time >= self.hold_time_required:
                        self.on_note_completed()
                else:
                    # Reset accuracy timer
                    self.accuracy_start_time = None
                    self.visual_feedback.update_timer(0.0)
                    self.visual_feedback.update_status("Match the target note")
    
    def on_audio_data(self, audio_data):
        """Handle audio data for spectrogram."""
        self.visual_feedback.set_audio_data(audio_data)
    
    def on_octave_changed(self, octave: int):
        """Handle octave selection change."""
        self.note_generator.set_octave(octave)
        config.set("default_octave", octave)
        self.generate_new_note()
        
    def on_new_note_requested(self):
        """Handle new note request."""
        self.generate_new_note()
        
    def on_drone_toggle(self, enabled: bool):
        """Handle drone mode toggle."""
        self.audio_core.enable_drone(enabled)
        if enabled and self.current_frequency > 0:
            self.audio_core.set_drone_frequency(self.current_frequency)
        config.set("drone_enabled", enabled)
    
    def on_note_completed(self):
        """Handle successful note completion."""
        self.visual_feedback.update_status("Note completed! ✓")
        self.accuracy_start_time = None
        self.visual_feedback.update_timer(0.0)
        
        # Auto-generate new note after short delay using our timer
        self.new_note_timer.start(1500)  # 1.5 second delay
    
    def generate_new_note(self):
        """Generate and display a new target note."""
        # Generate random note
        note_name, frequency = self.note_generator.generate_random_note()
        
        # Update state
        self.current_note_name = note_name
        self.current_frequency = frequency
        self.accuracy_start_time = None
        
        # Update visual display
        self.visual_feedback.set_target_note(note_name, frequency)
        self.visual_feedback.update_status("Sing the target note")
        self.visual_feedback.update_timer(0.0)
        self.visual_feedback.set_accuracy("red", 0)
        
        # Update drone frequency if enabled
        if self.audio_core.drone_enabled:
            self.audio_core.set_drone_frequency(frequency)
    
    def debug_audio_status(self):
        """Debug method to monitor audio status."""
        if self.audio_core.is_running:
            input_level = self.audio_core.get_input_level()
            perf_info = self.audio_core.get_performance_info()
            
            # Only print if there are issues or occasionally for monitoring
            if input_level < 1e-6:
                print(f"No audio input detected (level: {input_level:.8f})")
            elif input_level > 0.01:  # Significant input
                print(f"Audio input OK (level: {input_level:.4f}, freq: {perf_info['detected_frequency']:.1f}Hz)")
        else:
            print("Audio system not running")
    
    def closeEvent(self, a0):
        """Handle application close."""
        # Disconnect signals to prevent any issues
        self.audio_signals.frequency_detected.disconnect()
        self.audio_signals.audio_data_received.disconnect()
        
        # Stop debug timer
        if hasattr(self, 'debug_timer'):
            self.debug_timer.stop()
            
        # Stop new note timer
        if hasattr(self, 'new_note_timer'):
            self.new_note_timer.stop()
        
        # Stop audio
        self.audio_core.stop_audio()
        
        # Save configuration
        config.save()
        
        # Accept close event
        if a0:
            a0.accept()


def main():
    """Main entry point."""
    # Create application
    app = QApplication(sys.argv)
    app.setApplicationName("Voice Trainer")
    app.setOrganizationName("VoiceTrainer")
    
    # Set application style
    app.setStyle('Fusion')  # Modern cross-platform style
    
    # Create and show main window
    window = VoiceTrainer()
    window.show()
    
    # Run application
    try:
        sys.exit(app.exec_())
    except KeyboardInterrupt:
        # Handle Ctrl+C gracefully
        window.audio_core.stop_audio()
        sys.exit(0)


if __name__ == "__main__":
    main()
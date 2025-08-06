"""
Visual feedback for Voice Trainer - real-time spectrogram and pitch display.
Uses PyQtGraph for high-performance real-time visualization.
"""

import numpy as np
import pyqtgraph as pg
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QFont, QPalette
from scipy.fftpack import fft
from typing import Optional, Callable
import time

from config import config


class SpectrogramWidget(QWidget):
    """Real-time spectrogram display widget."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.setup_data()
        
    def setup_ui(self):
        """Set up the spectrogram UI."""
        layout = QVBoxLayout(self)
        
        # Create plot widget
        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setLabel('left', 'Frequency', 'Hz')
        self.plot_widget.setLabel('bottom', 'Time', 's')
        self.plot_widget.setTitle('Real-time Spectrogram')
        
        # Configure plot appearance
        self.plot_widget.setBackground('black')
        self.plot_widget.showGrid(x=True, y=True, alpha=0.3)
        
        # Set frequency range
        freq_low = config.get("frequency_range_low", 80)
        freq_high = config.get("frequency_range_high", 800)
        self.plot_widget.setYRange(freq_low, freq_high)
        
        # Create image item for spectrogram
        self.spectrogram_item = pg.ImageItem()
        self.plot_widget.addItem(self.spectrogram_item)
        
        # Create target frequency line
        self.target_line = pg.InfiniteLine(
            angle=0, 
            pen=pg.mkPen('yellow', width=2),
            label='Target'
        )
        self.plot_widget.addItem(self.target_line)
        
        # Create detected frequency line
        self.detected_line = pg.InfiniteLine(
            angle=0,
            pen=pg.mkPen('green', width=1),
            label='Detected'
        )
        self.plot_widget.addItem(self.detected_line)
        
        layout.addWidget(self.plot_widget)
        
    def setup_data(self):
        """Initialize data arrays for spectrogram."""
        self.fft_size = config.get("fft_size", 2048)
        self.sample_rate = config.get("sample_rate", 44100)
        
        # Spectrogram data (time x frequency)
        self.spectrogram_width = 200  # Time bins
        freq_bins = self.fft_size // 2
        self.spectrogram_data = np.zeros((freq_bins, self.spectrogram_width))
        
        # Frequency array for Y-axis
        self.frequencies = np.fft.fftfreq(self.fft_size, 1/self.sample_rate)[:freq_bins]
        
        # Target and detected frequencies
        self.target_frequency = 440.0
        self.detected_frequency = 0.0
        
        # Color map
        colormap = pg.colormap.get('viridis')
        self.spectrogram_item.setColorMap(colormap)
        
    def update_spectrogram(self, audio_data: np.ndarray):
        """Update spectrogram with new audio data."""
        if len(audio_data) < self.fft_size:
            return
            
        try:
            # Apply window to reduce spectral leakage
            windowed_data = audio_data[-self.fft_size:] * np.hanning(self.fft_size)
            
            # Compute FFT
            fft_data = np.abs(fft(windowed_data))[:self.fft_size//2]
            
            # Convert to dB scale
            fft_db = 20 * np.log10(fft_data + 1e-10)
            
            # Shift spectrogram data (scroll left)
            self.spectrogram_data = np.roll(self.spectrogram_data, -1, axis=1)
            
            # Add new column
            self.spectrogram_data[:, -1] = fft_db
            
            # Update image
            self.spectrogram_item.setImage(
                self.spectrogram_data.T,  # Transpose for correct orientation
                levels=[np.min(fft_db) - 10, np.max(fft_db)]
            )
            
            # Set scale and position
            freq_low = config.get("frequency_range_low", 80)
            freq_high = config.get("frequency_range_high", 800)
            
            # Find frequency range indices
            freq_low_idx = np.searchsorted(self.frequencies, freq_low)
            freq_high_idx = np.searchsorted(self.frequencies, freq_high)
            
            # Set image position
            self.spectrogram_item.setPos(0, freq_low)
            # Note: Scaling can be complex with ImageItem, 
            # for now we'll just set position
            
        except Exception as e:
            print(f"Error updating spectrogram: {e}")
    
    def set_target_frequency(self, frequency: float):
        """Set target frequency line."""
        self.target_frequency = frequency
        self.target_line.setValue(frequency)
        
    def set_detected_frequency(self, frequency: float, confidence: float = 1.0):
        """Set detected frequency line."""
        self.detected_frequency = frequency
        if frequency > 0 and confidence > 0.1:  # Only show if confident
            self.detected_line.setValue(frequency)
            self.detected_line.show()
        else:
            self.detected_line.hide()


class NoteDisplayWidget(QWidget):
    """Widget for displaying current note information."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        
    def setup_ui(self):
        """Set up note display UI."""
        layout = QVBoxLayout(self)
        
        # Note name label
        self.note_label = QLabel("A4")
        self.note_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        note_font = QFont()
        note_font.setPointSize(36)
        note_font.setBold(True)
        self.note_label.setFont(note_font)
        
        # Frequency label
        self.freq_label = QLabel("440.0 Hz")
        self.freq_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        freq_font = QFont()
        freq_font.setPointSize(18)
        self.freq_label.setFont(freq_font)
        
        # Accuracy indicator
        self.accuracy_label = QLabel("♪")
        self.accuracy_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        accuracy_font = QFont()
        accuracy_font.setPointSize(24)
        self.accuracy_label.setFont(accuracy_font)
        
        layout.addWidget(self.note_label)
        layout.addWidget(self.freq_label)
        layout.addWidget(self.accuracy_label)
        
    def set_target_note(self, note_name: str, frequency: float):
        """Set the target note display."""
        self.note_label.setText(note_name)
        self.freq_label.setText(f"{frequency:.1f} Hz")
        
    def set_accuracy(self, color: str, accuracy_percent: float = 0):
        """Set accuracy indicator color and optionally percentage."""
        if color == "green":
            self.accuracy_label.setStyleSheet("color: green")
            self.accuracy_label.setText("✓")
        elif color == "yellow":
            self.accuracy_label.setStyleSheet("color: orange")
            self.accuracy_label.setText("~")
        else:  # red
            self.accuracy_label.setStyleSheet("color: red")
            self.accuracy_label.setText("✗")


class ControlPanelWidget(QWidget):
    """Widget for control buttons and status display."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        
        # Callbacks
        self.octave_callback: Optional[Callable[[int], None]] = None
        self.new_note_callback: Optional[Callable[[], None]] = None
        self.drone_callback: Optional[Callable[[bool], None]] = None
        
    def setup_ui(self):
        """Set up control panel UI."""
        layout = QVBoxLayout(self)
        
        # Octave selection buttons
        octave_layout = QHBoxLayout()
        self.octave_buttons = {}
        
        for octave in [3, 4, 5]:
            btn = QPushButton(f"C{octave}")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, o=octave: self.on_octave_selected(o))
            self.octave_buttons[octave] = btn
            octave_layout.addWidget(btn)
        
        # Set default octave (C4)
        self.octave_buttons[4].setChecked(True)
        self.current_octave = 4
        
        # New note button
        self.new_note_btn = QPushButton("New Note")
        self.new_note_btn.clicked.connect(self.on_new_note)
        
        # Drone toggle
        self.drone_btn = QPushButton("Drone: OFF")
        self.drone_btn.setCheckable(True)
        self.drone_btn.clicked.connect(self.on_drone_toggle)
        
        # Status labels
        self.status_label = QLabel("Ready")
        self.accuracy_label = QLabel("Accuracy: 0%")
        self.timer_label = QLabel("Hold: 0.0s")
        
        # Add widgets to layout
        layout.addLayout(octave_layout)
        layout.addWidget(self.new_note_btn)
        layout.addWidget(self.drone_btn)
        layout.addWidget(self.status_label)
        layout.addWidget(self.accuracy_label)
        layout.addWidget(self.timer_label)
        
    def on_octave_selected(self, octave: int):
        """Handle octave selection."""
        # Uncheck other buttons
        for oct, btn in self.octave_buttons.items():
            btn.setChecked(oct == octave)
        
        self.current_octave = octave
        if self.octave_callback:
            self.octave_callback(octave)
            
    def on_new_note(self):
        """Handle new note button click."""
        if self.new_note_callback:
            self.new_note_callback()
            
    def on_drone_toggle(self):
        """Handle drone toggle."""
        enabled = self.drone_btn.isChecked()
        self.drone_btn.setText(f"Drone: {'ON' if enabled else 'OFF'}")
        if self.drone_callback:
            self.drone_callback(enabled)
    
    def set_octave_callback(self, callback: Callable[[int], None]):
        """Set callback for octave changes."""
        self.octave_callback = callback
        
    def set_new_note_callback(self, callback: Callable[[], None]):
        """Set callback for new note requests."""
        self.new_note_callback = callback
        
    def set_drone_callback(self, callback: Callable[[bool], None]):
        """Set callback for drone toggle."""
        self.drone_callback = callback
    
    def update_status(self, status: str):
        """Update status label."""
        self.status_label.setText(status)
        
    def update_accuracy(self, accuracy_percent: float):
        """Update accuracy display."""
        self.accuracy_label.setText(f"Accuracy: {accuracy_percent:.0f}%")
        
    def update_timer(self, hold_time: float):
        """Update hold timer display."""
        self.timer_label.setText(f"Hold: {hold_time:.1f}s")


class VisualFeedback(QWidget):
    """Main visual feedback widget combining all components."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.setup_timer()
        
    def setup_ui(self):
        """Set up main visual feedback UI."""
        layout = QVBoxLayout(self)
        
        # Top section: Note display and controls
        top_layout = QHBoxLayout()
        
        # Note display
        self.note_display = NoteDisplayWidget()
        top_layout.addWidget(self.note_display, 1)
        
        # Control panel
        self.control_panel = ControlPanelWidget()
        top_layout.addWidget(self.control_panel, 1)
        
        # Spectrogram (main display)
        self.spectrogram = SpectrogramWidget()
        
        # Add to main layout
        layout.addLayout(top_layout)
        layout.addWidget(self.spectrogram, 1)  # Give spectrogram most space
        
    def setup_timer(self):
        """Set up update timer."""
        self.display_timer = QTimer()
        self.display_timer.timeout.connect(self.update_display)
        # Start timer at configured FPS
        fps = config.get("update_rate_fps", 30)
        self.display_timer.start(1000 // fps)  # Convert FPS to ms interval
        
        # Callback functions
        self.audio_data_buffer = None
        
    def set_audio_data(self, audio_data: np.ndarray):
        """Set audio data for spectrogram update."""
        self.audio_data_buffer = audio_data.copy()
        
    def update_display(self):
        """Update all visual elements."""
        # Update spectrogram if we have new audio data
        if self.audio_data_buffer is not None:
            self.spectrogram.update_spectrogram(self.audio_data_buffer)
            self.audio_data_buffer = None
    
    def set_target_note(self, note_name: str, frequency: float):
        """Set target note for display."""
        self.note_display.set_target_note(note_name, frequency)
        self.spectrogram.set_target_frequency(frequency)
        
    def set_detected_frequency(self, frequency: float, confidence: float):
        """Set detected frequency for display."""
        self.spectrogram.set_detected_frequency(frequency, confidence)
        
    def set_accuracy(self, color: str, accuracy_percent: float = 0):
        """Set accuracy indicator."""
        self.note_display.set_accuracy(color, accuracy_percent)
        self.control_panel.update_accuracy(accuracy_percent)
        
    def update_status(self, status: str):
        """Update status display."""
        self.control_panel.update_status(status)
        
    def update_timer(self, hold_time: float):
        """Update hold timer."""
        self.control_panel.update_timer(hold_time)

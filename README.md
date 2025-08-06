# Voice Trainer

A real-time pitch training tool that provides simultaneous audio playback and visual feedback for voice training.

## Features

- **Real-time Audio Processing**: Simultaneous microphone input and synthesis output
- **Visual Feedback**: Live spectrogram showing frequency content over time
- **Drone Mode**: Continuous reference tone for ear training
- **Pitch Detection**: Real-time autocorrelation-based pitch detection
- **Accuracy Feedback**: Color-coded accuracy indicators with hold timing
- **Multiple Octaves**: Easy switching between C3, C4, and C5 ranges

## Quick Start

### Installation

```bash
# Install dependencies using uv (recommended)
uv add sounddevice numpy scipy PyQt5 pyqtgraph

# Or using requirements.txt
uv pip install -r requirements.txt
```

### Running

```bash
# Run the main application
python main.py

# Or test components first
python test_components.py

# If audio issues occur, run diagnostics
python test_audio_diagnostics.py
```

## How to Use

1. **Select Octave**: Click C3, C4, or C5 to choose your vocal range
2. **Generate Note**: Click "New Note" to get a random target note
3. **Enable Drone**: Toggle drone mode to hear the reference tone
4. **Sing Along**: Match your voice to the target frequency shown
5. **Hold Steady**: Keep the note accurate for 3+ seconds to complete

## Architecture

- `main.py` - Main application entry point
- `audio_core.py` - Audio synthesis and pitch detection
- `visual_feedback.py` - Real-time spectrogram and UI components
- `note_generator.py` - Musical note generation and theory
- `config.py` - Configuration management

## Configuration

Settings are automatically saved to `voice_trainer_config.json`. Key settings:

- `sample_rate`: Audio sample rate (default: 44100 Hz)
- `accuracy_threshold_cents`: Accuracy tolerance (default: ±20 cents)
- `hold_time_seconds`: Time to hold note for completion (default: 3.0s)
- `default_octave`: Starting octave (default: 4)

## Development Status

✅ **Completed (MVP)**:
- Core audio engine with synthesis and pitch detection
- Real-time spectrogram visualization 
- Note generation and accuracy checking
- Basic UI with controls and feedback
- Initial bug fixes and testing

🚧 **In Progress**:
- Testing on different audio hardware
- Performance optimization
- User experience improvements

📋 **Future Enhancements**:
- Additional training modes (scales, intervals)
- Session progress tracking
- Advanced spectral analysis features

## Troubleshooting

### Audio Issues
- **Run diagnostics first**: `python test_audio_diagnostics.py`
- Check that microphone and speakers are working
- Try different audio devices in system settings
- Ensure no other applications are using audio exclusively
- On Linux: Check ALSA/PulseAudio configuration

### Performance Issues  
- Close other audio applications
- Reduce `fft_size` in config for lower CPU usage
- Check that audio drivers are up to date

## Dependencies

- **sounddevice**: Real-time audio I/O
- **numpy**: Numerical computations
- **scipy**: Signal processing (filtering, FFT)
- **PyQt5**: GUI framework
- **pyqtgraph**: High-performance plotting

## License

MIT License - see LICENSE file for details.
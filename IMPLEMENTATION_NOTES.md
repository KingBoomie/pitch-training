# Implementation Challenges & Future Deferrals

## Development Setup Notes

### Python Package Management
- **Use UV**: Always use `uv` for Python package operations instead of pip/conda
- **Rationale**: uv is faster and more reliable for dependency management
- **Commands**: 
  - `uv add <package>` to add dependencies
  - `uv sync` to sync environment
  - `uv run <command>` to run commands in the environment

### Code Style Guidelines
- **Keep Code Concise**: Avoid verbose implementations, focus on essential functionality
- **No Trivial Getters/Setters**: Don't create simple getter/setter methods, use direct attribute access
- **Direct Access**: Prefer `obj.attribute` over `obj.get_attribute()` for simple properties
- **Minimal Boilerplate**: Focus on the core functionality, skip unnecessary abstractions
- **Avoid Naming Conflicts**: Be careful with method names that conflict with object attributes (e.g. `update_timer` method vs `update_timer` QTimer object)

## Bug Fixes & Lessons Learned

### Fixed: Timer Naming Conflict
- **Issue**: Method `update_timer()` conflicted with QTimer object `update_timer`
- **Error**: `TypeError: 'QTimer' object is not callable`
- **Solution**: Renamed QTimer to `display_timer` to avoid conflict
- **Lesson**: Always check for naming conflicts between methods and attributes

### Fixed: Config Set Method
- **Issue**: Config.set() only allowed keys in DEFAULT_CONFIG, causing silent failures
- **Solution**: Allow setting any key in memory, but only save valid ones to file
- **Lesson**: Make test failures visible rather than silent

### Fixed: ALSA Audio Underruns
- **Issue**: "ALSA lib pcm.c:8568:(snd_pcm_recover) underrun occurred" errors
- **Symptoms**: No audio output, no microphone input detection
- **Solutions Applied**:
  - Added multiple latency modes (low, high, default) with fallback
  - Added audio clipping prevention and never_drop_input option
  - Improved error handling in audio callback
  - Added audio level monitoring and debugging
- **Diagnostic Tool**: Created test_audio_diagnostics.py for troubleshooting
- **Lesson**: Audio hardware varies significantly, need robust fallback options

### Fixed: "Prickly" Audio Quality Issues
- **Issue**: Audio sounded "prickly" with pops, clicks, and discontinuities
- **Root Causes**:
  - Phase discontinuities in saw wave generation at buffer boundaries
  - Using filtfilt() for real-time processing (causes latency and artifacts)
  - Incorrect phase management across audio buffers
  - Buffer over/underflow issues
- **Solutions Applied**:
  - Fixed phase continuity calculation to avoid discontinuities
  - Replaced filtfilt() with simpler amplitude reduction for anti-aliasing
  - Added sine wave synthesis as clean fallback option
  - Improved phase management across buffer boundaries
  - Added synthesis mode configuration ("sine" vs "saw")
- **Enhanced Diagnostics**: Added audio quality tests to detect clicks/pops
- **Lesson**: Real-time audio synthesis requires careful phase management

## Hard to Implement - Defer to Future

### Audio Latency Optimization
- **Challenge**: Achieving <50ms total audio latency
- **Complexity**: Requires low-level audio driver optimization, buffer tuning
- **Defer Reason**: MVP can work with slightly higher latency (100-200ms)
- **Future Solution**: Use ASIO drivers on Windows, CoreAudio on macOS, ALSA on Linux

### Advanced Pitch Detection Algorithms
- **Challenge**: YIN algorithm, harmonic product spectrum, cepstral analysis
- **Complexity**: Complex mathematical implementations, requires extensive testing
- **Defer Reason**: Autocorrelation is sufficient for MVP
- **Future Solution**: Implement YIN for better accuracy with noisy signals

### Automatic Gain Control (AGC)
- **Challenge**: Preventing audio feedback, dynamic range adjustment
- **Complexity**: Real-time signal processing, threshold detection
- **Defer Reason**: Users can manually adjust volume levels initially
- **Future Solution**: Implement adaptive gain control with feedback detection

### Cross-Platform Audio Device Management
- **Challenge**: Different audio APIs per platform, device enumeration
- **Complexity**: Platform-specific code, error handling variations
- **Defer Reason**: Initial development can focus on one platform
- **Future Solution**: Abstract audio interface with platform-specific backends

### Advanced Spectral Analysis
- **Challenge**: Vibrato detection, harmonic analysis, formant tracking
- **Complexity**: Signal processing expertise, computational overhead
- **Defer Reason**: Basic spectrogram is sufficient for pitch training
- **Future Solution**: Add advanced analysis features in Phase 3

### Memory Management for Long Sessions
- **Challenge**: Circular buffers, memory leak prevention
- **Complexity**: Low-level memory management, performance profiling
- **Defer Reason**: Short training sessions won't reveal memory issues
- **Future Solution**: Implement proper buffer management and profiling

## Simplified MVP Decisions

### Use Higher-Level Libraries
- **Decision**: Use sounddevice instead of low-level audio APIs
- **Benefit**: Faster development, cross-platform support
- **Trade-off**: Less control over latency and audio parameters

### Basic Pitch Detection First
- **Decision**: Start with simple autocorrelation
- **Benefit**: Easier to implement and debug
- **Trade-off**: May be less accurate with background noise

### Fixed Audio Parameters
- **Decision**: Use fixed sample rate (44.1kHz), buffer size (1024)
- **Benefit**: Simplifies initial implementation
- **Trade-off**: May not work optimally on all systems

### PyQtGraph for Real-time Graphics
- **Decision**: Use PyQtGraph instead of matplotlib for real-time plotting
- **Benefit**: Better performance for real-time updates
- **Trade-off**: Less customization options initially

---
*Last updated: 2025-08-07*

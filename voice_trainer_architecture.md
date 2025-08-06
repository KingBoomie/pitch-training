# Refined Voice Training Tool Architecture

## Core Philosophy
**Focus First**: Generate well-defined musical notes, provide real-time visual feedback, enable simultaneous listening while singing for voice calibration.

## Performance Optimizations

### **Real-time Requirements**
- **Audio Latency**: <50ms total (input + processing + output)
- **Visual Update Rate**: 30 FPS minimum for smooth feedback
- **Memory Management**: Circular buffers for audio data
- **CPU Efficiency**: Vectorized operations with NumPy

### **Algorithm Choices**
- **Pitch Detection**: Autocorrelation (simpler than YIN, good enough for MVP)
- **Smoothing**: 5-point moving average to reduce jitter
- **FFT Size**: 2048 samples (good frequency resolution vs. speed trade-off)

## Development Phases

### **Phase 2: Polish** (1-2 weeks)
- Improved visual design and responsiveness
- Better error handling and edge cases
- User preference saving (octave, volume levels)
- Basic session logging

### **Phase 3: Enhancement** (Future)
- Additional training modes (sequences, call-response)
- Advanced visualizations (pitch contour, vibrato analysis)
- Export functionality and progress tracking

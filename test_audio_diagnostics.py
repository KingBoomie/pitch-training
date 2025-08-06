"""
Audio diagnostic tests for Voice Trainer.
These tests help identify audio hardware and configuration issues.
"""

import numpy as np
import sounddevice as sd
import time
from collections import deque


def test_audio_devices():
    """Test and list all available audio devices."""
    print("Audio Device Diagnostic")
    print("=" * 50)
    
    try:
        devices = sd.query_devices()
        hostapis = sd.query_hostapis()
        
        print(f"Found {len(devices)} audio devices:")
        print(f"Default input device: {sd.default.device[0]}")
        print(f"Default output device: {sd.default.device[1]}")
        print()
        
        for i, device in enumerate(devices):
            device_name = getattr(device, 'name', f'Device {i}')
            max_in = getattr(device, 'max_input_channels', 0)
            max_out = getattr(device, 'max_output_channels', 0)
            sample_rate = getattr(device, 'default_samplerate', 'Unknown')
            hostapi_idx = getattr(device, 'hostapi', 0)
            
            print(f"Device {i}: {device_name}")
            print(f"  Channels: in={max_in}, out={max_out}")
            print(f"  Sample rates: {sample_rate}")
            
            try:
                if isinstance(hostapi_idx, int) and hostapi_idx < len(hostapis):
                    hostapi_name = getattr(hostapis[hostapi_idx], 'name', 'Unknown')
                    print(f"  Host API: {hostapi_name}")
                else:
                    print(f"  Host API: Unknown")
            except (IndexError, TypeError):
                print(f"  Host API: Unknown")
            print()
            
        return True
    except Exception as e:
        print(f"Error querying devices: {e}")
        return False


def test_microphone_input(duration=3.0):
    """Test microphone input to see if we're getting signal."""
    print(f"Microphone Input Test ({duration}s)")
    print("=" * 30)
    print("Speak into your microphone...")
    
    sample_rate = 44100
    audio_data = []
    
    try:
        def audio_callback(indata, frames, time, status):
            if status:
                print(f"Audio status: {status}")
            audio_data.extend(indata[:, 0])  # Take first channel
        
        with sd.InputStream(callback=audio_callback, 
                           channels=1, 
                           samplerate=sample_rate,
                           blocksize=1024):
            time.sleep(duration)
        
        if audio_data:
            audio_array = np.array(audio_data)
            max_level = np.max(np.abs(audio_array))
            rms_level = np.sqrt(np.mean(np.power(audio_array, 2)))
            zero_count = np.sum(audio_array == 0)
            
            print(f"Samples recorded: {len(audio_array)}")
            print(f"Max amplitude: {max_level:.6f}")
            print(f"RMS level: {rms_level:.6f}")
            print(f"Zero samples: {zero_count}/{len(audio_array)} ({100*zero_count/len(audio_array):.1f}%)")
            
            if max_level < 1e-6:
                print("❌ No significant audio input detected")
                print("   Check microphone connection and permissions")
                return False
            elif zero_count > len(audio_array) * 0.8:
                print("⚠️  Mostly silence detected")
                print("   Try speaking louder or check microphone sensitivity")
                return False
            else:
                print("✅ Microphone input detected successfully")
                return True
        else:
            print("❌ No audio data captured")
            return False
            
    except Exception as e:
        print(f"❌ Microphone test failed: {e}")
        return False


def test_speaker_output(frequency=440.0, duration=2.0):
    """Test speaker output with a simple tone."""
    print(f"Speaker Output Test ({duration}s at {frequency}Hz)")
    print("=" * 40)
    print("You should hear a tone...")
    
    sample_rate = 44100
    
    try:
        # Generate a simple sine wave
        t = np.linspace(0, duration, int(sample_rate * duration))
        tone = 0.3 * np.sin(2 * np.pi * frequency * t)
        
        # Play the tone
        sd.play(tone, sample_rate)
        sd.wait()  # Wait for playback to complete
        
        print("✅ Tone playback completed")
        response = input("Did you hear the tone? (y/n): ").lower().strip()
        return response.startswith('y')
        
    except Exception as e:
        print(f"❌ Speaker test failed: {e}")
        return False


def test_duplex_stream(duration=5.0):
    """Test simultaneous input and output (duplex mode)."""
    print(f"Duplex Stream Test ({duration}s)")
    print("=" * 30)
    print("Testing simultaneous microphone and speaker...")
    print("You should hear a tone, and your voice should be monitored")
    
    sample_rate = 44100
    block_size = 1024
    
    # Monitoring data
    input_levels = deque(maxlen=100)
    output_active = True
    
    try:
        def audio_callback(indata, outdata, frames, time, status):
            if status:
                print(f"Stream status: {status}")
            
            # Monitor input level
            if indata is not None and len(indata) > 0:
                input_level = np.max(np.abs(indata))
                input_levels.append(input_level)
            
            # Generate output tone (440 Hz)
            if outdata is not None and output_active:
                t = np.arange(frames) / sample_rate
                tone = 0.2 * np.sin(2 * np.pi * 440 * t)
                if outdata.ndim > 1:
                    outdata[:, 0] = tone
                    outdata[:, 1] = tone
                else:
                    outdata[:] = tone
            else:
                if outdata is not None:
                    outdata.fill(0)
        
        print("Starting duplex stream...")
        with sd.Stream(callback=audio_callback,
                      channels=[1, 2],  # mono in, stereo out
                      samplerate=sample_rate,
                      blocksize=block_size):
            
            start_time = time.time()
            while time.time() - start_time < duration:
                time.sleep(0.1)
                if input_levels:
                    current_level = input_levels[-1]
                    print(f"\rInput level: {current_level:.6f}", end="", flush=True)
            
            print()  # New line after monitoring
        
        # Analyze results
        if input_levels:
            max_input = max(input_levels)
            avg_input = sum(input_levels) / len(input_levels)
            
            print(f"Input monitoring results:")
            print(f"  Max input level: {max_input:.6f}")
            print(f"  Average input level: {avg_input:.6f}")
            
            if max_input > 1e-5:
                print("✅ Duplex mode working - input detected")
                return True
            else:
                print("❌ No input detected in duplex mode")
                return False
        else:
            print("❌ No input monitoring data")
            return False
            
    except Exception as e:
        print(f"❌ Duplex test failed: {e}")
        return False


def test_audio_quality(frequency=440.0, duration=5.0):
    """Test audio quality for pops, clicks, and discontinuities."""
    print(f"Audio Quality Test ({duration}s at {frequency}Hz)")
    print("=" * 40)
    print("Listen for pops, clicks, or prickly sounds...")
    
    sample_rate = 44100
    block_size = 1024
    
    # Test different synthesis methods
    synthesis_methods = [
        ("Simple Sine", lambda t: 0.3 * np.sin(2 * np.pi * frequency * t)),
        ("Saw Wave (Raw)", lambda t: 0.3 * (2 * (t * frequency - np.floor(t * frequency + 0.5)))),
        ("Saw Wave (Filtered)", None)  # We'll handle this specially
    ]
    
    for method_name, wave_func in synthesis_methods:
        print(f"\nTesting: {method_name}")
        
        try:
            if method_name == "Saw Wave (Filtered)":
                # Test the actual synthesis method from audio_core
                from audio_core import AudioCore
                audio_core = AudioCore()
                
                def audio_callback(outdata, frames, time, status):
                    if status:
                        print(f"Audio status during {method_name}: {status}")
                    
                    try:
                        # Generate using audio_core method
                        synthesized = audio_core._generate_saw_wave(frequency, frames)
                        
                        if outdata.ndim > 1:
                            outdata[:, 0] = synthesized
                            outdata[:, 1] = synthesized
                        else:
                            outdata[:] = synthesized
                    except Exception as e:
                        print(f"Error in synthesis: {e}")
                        outdata.fill(0)
                
                with sd.OutputStream(callback=audio_callback,
                                   channels=2,
                                   samplerate=sample_rate,
                                   blocksize=block_size):
                    time.sleep(2.0)
                    
            else:
                # Use real-time generation instead of pre-generated waveform
                phase = [0.0]  # Mutable reference for phase tracking
                
                def monitored_callback(outdata, frames, time, status):
                    if status:
                        print(f"Audio status during {method_name}: {status}")
                    
                    try:
                        # Generate real-time samples
                        t = np.arange(frames) / sample_rate + phase[0]
                        samples = wave_func(t)
                        phase[0] += frames / sample_rate
                        
                        if outdata.ndim > 1:
                            outdata[:, 0] = samples
                            outdata[:, 1] = samples
                        else:
                            outdata[:] = samples
                    except Exception as e:
                        print(f"Synthesis error: {e}")
                        outdata.fill(0)
                
                with sd.OutputStream(callback=monitored_callback,
                                   channels=2,
                                   samplerate=sample_rate,
                                   blocksize=1024):  # Use known good buffer size
                    time.sleep(2.0)
            
            response = input(f"Did {method_name} sound clean? (y/n): ").lower().strip()
            if not response.startswith('y'):
                print(f"  ❌ {method_name} has audio quality issues")
            else:
                print(f"  ✅ {method_name} sounds clean")
                
        except Exception as e:
            print(f"  ❌ {method_name} failed: {e}")


def test_buffer_continuity():
    """Test for buffer discontinuities that cause pops/clicks."""
    print("Buffer Continuity Test")
    print("=" * 25)
    
    sample_rate = 44100
    frequency = 440.0
    
    # Test different buffer sizes
    buffer_sizes = [128, 256, 512, 1024, 2048, 4096]
    
    for block_size in buffer_sizes:
        print(f"Testing buffer size: {block_size}")
        
        # Track phase continuity
        phase = [0.0]  # Use list for mutable reference
        discontinuity_count = [0]
        
        def continuity_callback(outdata, frames, time, status):
            if status:
                discontinuity_count[0] += 1
                print(f"  Status issue: {status}")
            
            # Generate continuous sine wave
            t = np.arange(frames) / sample_rate
            wave = 0.3 * np.sin(2 * np.pi * frequency * (t + phase[0]))
            
            # Update phase for next buffer
            phase[0] += frames / sample_rate
            
            if outdata.ndim > 1:
                outdata[:, 0] = wave
                outdata[:, 1] = wave
            else:
                outdata[:] = wave
        
        try:
            with sd.OutputStream(callback=continuity_callback,
                               channels=2,
                               samplerate=sample_rate,
                               blocksize=block_size,
                               latency='low'):
                time.sleep(1.0)
            
            if discontinuity_count[0] == 0:
                print(f"  ✅ Buffer size {block_size}: No discontinuities")
            else:
                print(f"  ⚠️  Buffer size {block_size}: {discontinuity_count[0]} discontinuities")
                
        except Exception as e:
            print(f"  ❌ Buffer size {block_size}: {e}")


def test_phase_continuity():
    """Test our saw wave generator for phase discontinuities."""
    print("Phase Continuity Test")
    print("=" * 20)
    
    from audio_core import AudioCore
    
    audio_core = AudioCore()
    frequency = 440.0
    
    # Generate several consecutive buffers
    buffer_size = 1024
    num_buffers = 5
    
    print(f"Generating {num_buffers} consecutive buffers...")
    
    all_samples = []
    for i in range(num_buffers):
        buffer = audio_core._generate_saw_wave(frequency, buffer_size)
        all_samples.extend(buffer)
        print(f"Buffer {i+1}: range [{np.min(buffer):.3f}, {np.max(buffer):.3f}]")
    
    # Check for large jumps between buffers
    samples_array = np.array(all_samples)
    buffer_boundaries = list(range(buffer_size, len(samples_array), buffer_size))
    
    print("\nChecking buffer boundaries for discontinuities...")
    max_discontinuity = 0
    
    for boundary in buffer_boundaries:
        if boundary < len(samples_array):
            jump = abs(samples_array[boundary] - samples_array[boundary-1])
            if jump > 0.1:  # Significant jump
                print(f"  ⚠️  Large jump at boundary {boundary}: {jump:.3f}")
            max_discontinuity = max(max_discontinuity, jump)
    
    print(f"Maximum discontinuity: {max_discontinuity:.3f}")
    
    if max_discontinuity < 0.05:
        print("✅ Phase continuity good")
        return True
    else:
        print("❌ Phase discontinuity detected")
        return False


def main():
    """Run all audio diagnostic tests."""
    print("Voice Trainer Audio Diagnostics")
    print("=" * 50)
    print()
    
    tests_passed = 0
    total_tests = 5
    
    # Test 1: Device enumeration
    if test_audio_devices():
        tests_passed += 1
    print()
    
    # Test 2: Microphone input
    if test_microphone_input():
        tests_passed += 1
    print()
    
    # Test 3: Speaker output
    if test_speaker_output():
        tests_passed += 1
    print()
    
    # Test 4: Duplex mode
    if test_duplex_stream():
        tests_passed += 1
    print()
    
    # Test 5: Audio quality and continuity
    print("Testing audio quality...")
    test_audio_quality()
    print()
    
    test_buffer_continuity()
    print()
    
    if test_phase_continuity():
        tests_passed += 1
    else:
        print("⚠️  Phase continuity issues detected")
    print()
    
    # Summary
    print("=" * 50)
    print(f"Audio Diagnostic Summary: {tests_passed}/{total_tests} tests passed")
    
    if tests_passed == total_tests:
        print("✅ All audio tests passed - hardware should work with Voice Trainer")
    elif tests_passed >= 3:
        print("⚠️  Most tests passed - Voice Trainer may work with some issues")
    else:
        print("❌ Multiple audio tests failed - check hardware and drivers")
    
    print()
    print("Common fixes for audio issues:")
    print("- Check microphone/speaker connections")
    print("- Verify audio device permissions")
    print("- Close other audio applications")
    print("- Try different audio devices in system settings")
    print("- Update audio drivers")


if __name__ == "__main__":
    main()

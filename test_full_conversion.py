#!/usr/bin/env python3
"""
Full VR180 conversion test with a sample video
"""

import sys
from pathlib import Path
import cv2
import numpy as np
import tempfile
import os

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

try:
    from video_processor import VR180Processor
    print("✅ Successfully imported VR180Processor")
except ImportError as e:
    print(f"❌ Failed to import VR180Processor: {e}")
    sys.exit(1)

def create_test_video(output_path: str, duration_seconds: int = 3, fps: int = 10):
    """
    Create a simple test video for conversion testing
    
    Args:
        output_path (str): Path to save the test video
        duration_seconds (int): Duration of the video in seconds
        fps (int): Frames per second
    """
    print(f"Creating test video: {output_path}")
    
    # Video properties
    width, height = 640, 480
    total_frames = duration_seconds * fps
    
    # Create video writer
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    if not out.isOpened():
        raise Exception("Failed to create video writer")
    
    # Generate frames with moving colored rectangles
    for frame_num in range(total_frames):
        # Create a frame with gradient background
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        
        # Add gradient background
        for y in range(height):
            frame[y, :, 0] = int(255 * y / height)  # Red gradient
            frame[y, :, 1] = int(128 * (1 - y / height))  # Green gradient
            frame[y, :, 2] = 100  # Constant blue
        
        # Add moving rectangle for depth variation
        rect_x = int((frame_num / total_frames) * (width - 100))
        rect_y = height // 2 - 50
        cv2.rectangle(frame, (rect_x, rect_y), (rect_x + 100, rect_y + 100), (255, 255, 255), -1)
        
        # Add some text
        cv2.putText(frame, f'Frame {frame_num}', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
        
        out.write(frame)
    
    out.release()
    print(f"✅ Test video created: {output_path}")

def test_full_conversion():
    """
    Test the complete VR180 conversion pipeline
    """
    print("\n=== Testing Full VR180 Conversion Pipeline ===")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        
        # Create test video
        input_video = temp_path / "test_input.mp4"
        output_video = temp_path / "test_vr180_output.mp4"
        
        try:
            # Step 1: Create test video
            create_test_video(str(input_video))
            
            # Step 2: Initialize processor
            print("\nInitializing VR180 processor...")
            processor = VR180Processor(fast_mode=True)  # Use fast mode for testing
            
            # Step 3: Convert to VR180
            print("\nStarting VR180 conversion...")
            
            def progress_callback(progress, message):
                print(f"Progress: {progress}% - {message}")
            
            success = processor.convert_to_vr180(
                input_path=str(input_video),
                output_path=str(output_video),
                progress_callback=progress_callback
            )
            
            if success:
                print(f"\n✅ VR180 conversion completed successfully!")
                
                # Check if output file exists and has reasonable size
                if output_video.exists():
                    file_size = output_video.stat().st_size
                    print(f"✅ Output file exists: {output_video}")
                    print(f"✅ Output file size: {file_size / (1024*1024):.2f} MB")
                    
                    # Try to read the output video to verify it's valid
                    cap = cv2.VideoCapture(str(output_video))
                    if cap.isOpened():
                        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                        fps = cap.get(cv2.CAP_PROP_FPS)
                        
                        print(f"✅ Output video properties:")
                        print(f"   - Frames: {frame_count}")
                        print(f"   - Resolution: {width}x{height}")
                        print(f"   - FPS: {fps}")
                        
                        # Read first frame to verify content
                        ret, frame = cap.read()
                        if ret:
                            print(f"✅ Successfully read first frame: {frame.shape}")
                        else:
                            print("⚠️ Could not read first frame")
                        
                        cap.release()
                        
                        print("\n🎉 FULL VR180 CONVERSION TEST PASSED!")
                        print("\n💡 The VR180 conversion is working correctly.")
                        print("   If Streamlit app isn't converting videos, check:")
                        print("   1. File upload handling in Streamlit")
                        print("   2. Session state management")
                        print("   3. Threading issues")
                        print("   4. Error handling and user feedback")
                        
                        return True
                    else:
                        print("❌ Could not open output video file")
                        return False
                else:
                    print("❌ Output file was not created")
                    return False
            else:
                print("❌ VR180 conversion failed")
                return False
                
        except Exception as e:
            print(f"❌ Full conversion test failed: {e}")
            import traceback
            traceback.print_exc()
            return False

def main():
    """
    Main test function
    """
    print("🎬 Full VR180 Conversion Test")
    print("=" * 50)
    
    success = test_full_conversion()
    
    if success:
        print("\n✅ ALL TESTS PASSED - VR180 conversion is working!")
    else:
        print("\n❌ TESTS FAILED - VR180 conversion has issues")

if __name__ == "__main__":
    main()
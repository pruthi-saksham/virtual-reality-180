#!/usr/bin/env python3
"""
Debug script to test VR180 conversion functionality
"""

import sys
from pathlib import Path
import cv2
import numpy as np

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

try:
    from video_processor import VR180Processor
    print("✅ Successfully imported VR180Processor")
except ImportError as e:
    print(f"❌ Failed to import VR180Processor: {e}")
    sys.exit(1)

def test_processor_initialization():
    """
    Test if the VR180Processor can be initialized properly
    """
    print("\n=== Testing Processor Initialization ===")
    try:
        # Test fast mode first
        processor = VR180Processor(fast_mode=True)
        print("✅ Fast mode processor initialized successfully")
        
        # Test AI mode
        processor_ai = VR180Processor(fast_mode=False)
        print("✅ AI mode processor initialized successfully")
        
        return processor
    except Exception as e:
        print(f"❌ Processor initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_frame_processing(processor):
    """
    Test processing a single frame
    """
    print("\n=== Testing Frame Processing ===")
    try:
        # Create a test frame (640x480 RGB)
        test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        print(f"Created test frame with shape: {test_frame.shape}")
        
        # Process the frame
        print("Processing test frame...")
        vr180_frame = processor.process_frame(test_frame)
        print(f"✅ Frame processed successfully! Output shape: {vr180_frame.shape}")
        
        return True
    except Exception as e:
        print(f"❌ Frame processing failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_depth_estimation(processor):
    """
    Test depth estimation functionality
    """
    print("\n=== Testing Depth Estimation ===")
    try:
        # Create a test frame
        test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        print(f"Testing depth estimation on frame: {test_frame.shape}")
        
        # Test depth estimation
        depth_map = processor.estimate_depth(test_frame)
        print(f"✅ Depth estimation successful! Depth map shape: {depth_map.shape}")
        
        return True
    except Exception as e:
        print(f"❌ Depth estimation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_stereoscopic_creation(processor):
    """
    Test stereoscopic pair creation
    """
    print("\n=== Testing Stereoscopic Pair Creation ===")
    try:
        # Create test frame and depth map
        test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        depth_map = np.random.rand(480, 640).astype(np.float32)
        
        print(f"Testing stereoscopic creation with frame: {test_frame.shape}, depth: {depth_map.shape}")
        
        # Create stereoscopic pair
        left_frame, right_frame = processor.create_stereoscopic_pair(test_frame, depth_map)
        print(f"✅ Stereoscopic pair created! Left: {left_frame.shape}, Right: {right_frame.shape}")
        
        return True
    except Exception as e:
        print(f"❌ Stereoscopic pair creation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """
    Main debug function
    """
    print("🔍 VR180 Conversion Debug Tool")
    print("=" * 50)
    
    # Test processor initialization
    processor = test_processor_initialization()
    if not processor:
        print("\n❌ Cannot continue - processor initialization failed")
        return
    
    # Test depth estimation
    if not test_depth_estimation(processor):
        print("\n⚠️ Depth estimation failed - trying frame processing anyway")
    
    # Test stereoscopic creation
    if not test_stereoscopic_creation(processor):
        print("\n⚠️ Stereoscopic creation failed - trying frame processing anyway")
    
    # Test frame processing
    if test_frame_processing(processor):
        print("\n✅ All core functionality working!")
        print("\n💡 The VR180 conversion should work. Check:")
        print("   1. File upload process in Streamlit")
        print("   2. FFmpeg path and installation")
        print("   3. Temporary directory permissions")
        print("   4. Video file format compatibility")
    else:
        print("\n❌ Core functionality failed - VR180 conversion won't work")

if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
Sample Video Generator for VR180 Platform Demo

This script creates a sample 2D video with depth variation for demonstrating
the VR180 conversion capabilities. The generated video includes various scenes
that work well with depth estimation algorithms.

Usage:
    python create_sample_video.py

Requirements:
    - opencv-python
    - numpy
    - pillow
"""

import cv2
import numpy as np
from pathlib import Path
import math

def create_sample_video(output_path="sample_2d_video.mp4", duration=30, fps=30):
    """
    Create a sample 2D video with depth variation for VR180 conversion demo.
    
    Args:
        output_path (str): Output video file path
        duration (int): Video duration in seconds
        fps (int): Frames per second
    """
    # Video properties
    width, height = 1920, 1080
    total_frames = duration * fps
    
    # Initialize video writer
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    print(f"Creating sample video: {output_path}")
    print(f"Duration: {duration}s, FPS: {fps}, Resolution: {width}x{height}")
    
    for frame_num in range(total_frames):
        # Create frame with depth variation
        frame = create_depth_scene(frame_num, total_frames, width, height)
        
        # Add progress indicator
        progress = (frame_num + 1) / total_frames
        add_progress_text(frame, progress, frame_num, fps)
        
        # Write frame
        out.write(frame)
        
        # Show progress
        if frame_num % (fps * 2) == 0:  # Every 2 seconds
            print(f"Progress: {progress:.1%} ({frame_num + 1}/{total_frames} frames)")
    
    # Release video writer
    out.release()
    print(f"Sample video created successfully: {output_path}")
    print(f"File size: {Path(output_path).stat().st_size / (1024*1024):.1f} MB")

def create_depth_scene(frame_num, total_frames, width, height):
    """
    Create a frame with various depth elements for testing depth estimation.
    
    Args:
        frame_num (int): Current frame number
        total_frames (int): Total number of frames
        width (int): Frame width
        height (int): Frame height
    
    Returns:
        numpy.ndarray: Generated frame
    """
    # Create base frame
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    
    # Calculate animation progress
    progress = frame_num / total_frames
    time = progress * 2 * math.pi
    
    # Scene 1: Moving spheres with different depths (0-33%)
    if progress < 0.33:
        create_moving_spheres_scene(frame, time, width, height)
        add_scene_text(frame, "Scene 1: Moving Spheres", "Objects at different depths")
    
    # Scene 2: Geometric patterns with depth (33-66%)
    elif progress < 0.66:
        create_geometric_scene(frame, time, width, height)
        add_scene_text(frame, "Scene 2: Geometric Patterns", "Layered geometric shapes")
    
    # Scene 3: Landscape with foreground/background (66-100%)
    else:
        create_landscape_scene(frame, time, width, height)
        add_scene_text(frame, "Scene 3: Landscape", "Foreground and background elements")
    
    return frame

def create_moving_spheres_scene(frame, time, width, height):
    """
    Create a scene with moving spheres at different depths.
    """
    # Background gradient
    for y in range(height):
        intensity = int(50 + 30 * y / height)
        frame[y, :] = [intensity, intensity//2, intensity//3]
    
    # Large sphere (background)
    center_x = width // 2 + int(100 * math.sin(time * 0.5))
    center_y = height // 2 + int(50 * math.cos(time * 0.3))
    cv2.circle(frame, (center_x, center_y), 150, (100, 150, 200), -1)
    cv2.circle(frame, (center_x, center_y), 150, (150, 200, 255), 3)
    
    # Medium spheres (middle ground)
    for i in range(3):
        angle = time + i * 2 * math.pi / 3
        x = width // 2 + int(200 * math.cos(angle))
        y = height // 2 + int(100 * math.sin(angle))
        color = [int(128 + 127 * math.sin(angle + i)), 
                int(128 + 127 * math.cos(angle + i)), 
                int(128 + 127 * math.sin(angle * 2 + i))]
        cv2.circle(frame, (x, y), 80, color, -1)
        cv2.circle(frame, (x, y), 80, (255, 255, 255), 2)
    
    # Small spheres (foreground)
    for i in range(5):
        angle = time * 2 + i * 2 * math.pi / 5
        x = width // 2 + int(300 * math.cos(angle))
        y = height // 2 + int(150 * math.sin(angle))
        cv2.circle(frame, (x, y), 40, (255, 255, 100), -1)
        cv2.circle(frame, (x, y), 40, (255, 255, 255), 2)

def create_geometric_scene(frame, time, width, height):
    """
    Create a scene with geometric patterns at different depths.
    """
    # Background pattern
    for i in range(0, width, 40):
        for j in range(0, height, 40):
            intensity = int(80 + 40 * math.sin(i/50 + time) * math.cos(j/50 + time))
            cv2.rectangle(frame, (i, j), (i+35, j+35), (intensity, intensity//2, intensity//3), -1)
    
    # Rotating rectangles (background layer)
    center_x, center_y = width // 2, height // 2
    for i in range(4):
        angle = time + i * math.pi / 2
        size = 200 - i * 30
        points = []
        for corner in range(4):
            corner_angle = angle + corner * math.pi / 2
            x = center_x + int(size * math.cos(corner_angle))
            y = center_y + int(size * math.sin(corner_angle))
            points.append([x, y])
        
        color = [int(100 + 100 * math.sin(angle + i)), 
                int(100 + 100 * math.cos(angle + i)), 
                int(100 + 100 * math.sin(angle * 2 + i))]
        cv2.fillPoly(frame, [np.array(points)], color)
        cv2.polylines(frame, [np.array(points)], True, (255, 255, 255), 2)
    
    # Moving triangles (foreground)
    for i in range(3):
        angle = time * 1.5 + i * 2 * math.pi / 3
        x = center_x + int(250 * math.cos(angle))
        y = center_y + int(150 * math.sin(angle))
        
        triangle = np.array([
            [x, y - 50],
            [x - 43, y + 25],
            [x + 43, y + 25]
        ])
        
        cv2.fillPoly(frame, [triangle], (255, 200, 100))
        cv2.polylines(frame, [triangle], True, (255, 255, 255), 3)

def create_landscape_scene(frame, time, width, height):
    """
    Create a landscape scene with foreground and background elements.
    """
    # Sky gradient
    for y in range(height // 2):
        intensity = int(200 - 100 * y / (height // 2))
        frame[y, :] = [intensity, intensity + 20, 255]
    
    # Ground gradient
    for y in range(height // 2, height):
        intensity = int(100 + 50 * (y - height // 2) / (height // 2))
        frame[y, :] = [intensity//3, intensity, intensity//2]
    
    # Mountains (background)
    mountain_points = []
    for x in range(0, width, 20):
        peak_height = int(height * 0.3 + 100 * math.sin(x / 200 + time * 0.2))
        mountain_points.append([x, height // 2 + peak_height])
    
    mountain_points.append([width, height])
    mountain_points.append([0, height])
    cv2.fillPoly(frame, [np.array(mountain_points)], (80, 100, 120))
    
    # Trees (middle ground)
    for i in range(8):
        x = int(width * (i + 0.5) / 8 + 50 * math.sin(time + i))
        tree_height = int(150 + 50 * math.sin(i + time * 0.5))
        tree_base = height - 50
        
        # Tree trunk
        cv2.rectangle(frame, (x-10, tree_base-tree_height), (x+10, tree_base), (101, 67, 33), -1)
        
        # Tree crown
        cv2.circle(frame, (x, tree_base-tree_height), 40, (34, 139, 34), -1)
        cv2.circle(frame, (x, tree_base-tree_height), 40, (0, 255, 0), 2)
    
    # Rocks (foreground)
    for i in range(5):
        x = int(width * i / 4 + 100 * math.cos(time + i))
        y = height - 30
        size = int(30 + 20 * math.sin(i + time))
        cv2.ellipse(frame, (x, y), (size, size//2), 0, 0, 180, (128, 128, 128), -1)
        cv2.ellipse(frame, (x, y), (size, size//2), 0, 0, 180, (200, 200, 200), 2)

def add_scene_text(frame, title, description):
    """
    Add scene title and description to the frame.
    """
    # Title
    cv2.putText(frame, title, (50, 80), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 3)
    cv2.putText(frame, title, (50, 80), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 0), 2)
    
    # Description
    cv2.putText(frame, description, (50, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    cv2.putText(frame, description, (50, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 1)

def add_progress_text(frame, progress, frame_num, fps):
    """
    Add progress indicator and timestamp to the frame.
    """
    # Progress bar
    bar_width = 300
    bar_height = 20
    bar_x = frame.shape[1] - bar_width - 50
    bar_y = 50
    
    # Background
    cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height), (50, 50, 50), -1)
    
    # Progress fill
    fill_width = int(bar_width * progress)
    cv2.rectangle(frame, (bar_x, bar_y), (bar_x + fill_width, bar_y + bar_height), (0, 255, 0), -1)
    
    # Border
    cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height), (255, 255, 255), 2)
    
    # Progress text
    progress_text = f"{progress:.1%}"
    cv2.putText(frame, progress_text, (bar_x + bar_width + 10, bar_y + 15), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    
    # Timestamp
    timestamp = f"{frame_num // fps:02d}:{(frame_num % fps) * 1000 // fps:03d}ms"
    cv2.putText(frame, timestamp, (bar_x, bar_y + 40), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

def main():
    """
    Main function to create the sample video.
    """
    # Create demo directory if it doesn't exist
    demo_dir = Path(__file__).parent
    demo_dir.mkdir(exist_ok=True)
    
    # Output path
    output_path = demo_dir / "sample_2d_video.mp4"
    
    print("VR180 Platform - Sample Video Generator")
    print("=" * 50)
    
    try:
        # Create sample video
        create_sample_video(str(output_path), duration=30, fps=30)
        
        print("\n✅ Sample video created successfully!")
        print(f"📁 Location: {output_path}")
        print(f"📊 File size: {output_path.stat().st_size / (1024*1024):.1f} MB")
        print("\n🎬 Video features:")
        print("   • Multiple scenes with depth variation")
        print("   • Moving objects at different depths")
        print("   • Geometric patterns and landscapes")
        print("   • Progress indicators and timestamps")
        print("\n🚀 Ready for VR180 conversion testing!")
        
    except Exception as e:
        print(f"❌ Error creating sample video: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
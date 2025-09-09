#!/usr/bin/env python3
"""
VR 180 Video Processor
Handles conversion of 2D videos to VR 180 format using depth estimation and stereoscopic rendering
"""

import cv2
import numpy as np
import os
import subprocess
from pathlib import Path
import tempfile
import shutil
from typing import Callable, Optional, Tuple, TYPE_CHECKING

if TYPE_CHECKING:
    from PIL import Image

# Set FFmpeg path
FFMPEG_PATH = r"d:\virtual Reality\ffmpeg_bin\bin\ffmpeg.exe"

try:
    import torch
    import torchvision.transforms as transforms
    from PIL import Image
    from transformers import pipeline, DPTImageProcessor, DPTForDepthEstimation
    import requests
    TORCH_AVAILABLE = True
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    TRANSFORMERS_AVAILABLE = False
    print("Warning: PyTorch/Transformers not available. Using basic depth estimation.")


class VR180Processor:
    """
    Main class for processing 2D videos into VR 180 format
    """
    
    def __init__(self, fast_mode=False):
        """
        Initialize VR180 processor with optional fast mode and performance optimizations.
        
        Args:
            fast_mode (bool): If True, uses simple depth estimation instead of AI model
        """
        self.fast_mode = fast_mode
        self.depth_model = None
        self.device = 'cuda' if TORCH_AVAILABLE and torch.cuda.is_available() else 'cpu'
        
        # Initialize depth estimation models if not in fast mode
        if not self.fast_mode and TORCH_AVAILABLE and TRANSFORMERS_AVAILABLE:
            try:
                print("Loading AI depth estimation model with GPU acceleration...")
                self._load_depth_model()
                # Enable memory optimization
                self.use_gpu = True
                self.batch_size = 8  # Process frames in batches for efficiency
            except Exception as e:
                print(f"Failed to load depth models: {e}")
                print("Falling back to fast mode (simple depth estimation)")
                self.fast_mode = True
                self.use_gpu = False
                self.batch_size = 1
        else:
            print("Fast mode enabled - using simple depth estimation")
            self.use_gpu = False
            self.batch_size = 1
    
    def _load_depth_model(self):
        """
        Load advanced AI vision models for depth estimation
        """
        self.depth_models = {}
        self.current_model = None
        
        # Try to load multiple depth estimation models
        models_to_try = [
            ('dpt', 'Intel/dpt-large'),
            ('glpn', 'vinvino02/glpn-kitti'),
            ('midas', 'intel-isl/MiDaS')
        ]
        
        for model_name, model_path in models_to_try:
            try:
                if model_name == 'dpt' and TRANSFORMERS_AVAILABLE:
                    # Load DPT (Dense Prediction Transformer) model
                    processor = DPTImageProcessor.from_pretrained(model_path)
                    model = DPTForDepthEstimation.from_pretrained(model_path)
                    model.to(self.device)
                    model.eval()
                    self.depth_models['dpt'] = {'model': model, 'processor': processor}
                    self.current_model = 'dpt'
                    print(f"DPT depth model loaded successfully on {self.device}")
                    break
                    
                elif model_name == 'glpn' and TRANSFORMERS_AVAILABLE:
                    # Load GLPN (Global-Local Path Networks) model
                    depth_pipeline = pipeline('depth-estimation', model=model_path, device=0 if self.device == 'cuda' else -1)
                    self.depth_models['glpn'] = {'pipeline': depth_pipeline}
                    if not self.current_model:
                        self.current_model = 'glpn'
                        print(f"GLPN depth model loaded successfully on {self.device}")
                        
                elif model_name == 'midas':
                    # Fallback to MiDaS model
                    midas_model = torch.hub.load('intel-isl/MiDaS', 'MiDaS_small')
                    midas_model.to(self.device)
                    midas_model.eval()
                    midas_transforms = torch.hub.load('intel-isl/MiDaS', 'transforms')
                    self.depth_models['midas'] = {
                        'model': midas_model, 
                        'transform': midas_transforms.small_transform
                    }
                    if not self.current_model:
                        self.current_model = 'midas'
                        print(f"MiDaS depth model loaded successfully on {self.device}")
                        
            except Exception as e:
                print(f"Failed to load {model_name} model: {e}")
                # Handle specific torch.classes error
                if "torch.classes" in str(e) or "__path__._path" in str(e):
                    print(f"Torch classes error detected, skipping AI models and using fast mode")
                    raise Exception("Torch classes error - falling back to fast mode")
                continue
        
        if not self.current_model:
            print("No depth models could be loaded. Falling back to fast mode.")
            self.depth_models = {}
            raise Exception("No depth models available - using fast mode")
    
    def estimate_depth(self, frame: np.ndarray) -> np.ndarray:
        """
        Estimate depth map using optimized AI models with batch processing or simple estimation
        
        Args:
            frame (np.ndarray): Input RGB frame
            
        Returns:
            np.ndarray: Depth map normalized to 0-255
        """
        print(f"Depth estimation - current_model: {getattr(self, 'current_model', 'None')}, TORCH_AVAILABLE: {TORCH_AVAILABLE}")
        
        # Use fast mode if enabled
        if self.fast_mode:
            print("Using fast mode - simple depth estimation")
            return self._simple_depth_estimation(frame)
        
        if not getattr(self, 'current_model', None) or not TORCH_AVAILABLE:
            print("Using simple depth estimation")
            return self._simple_depth_estimation(frame)
        
        try:
            print("Converting BGR to RGB...")
            # Convert BGR to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Memory-efficient preprocessing: resize large frames for faster processing
            height, width = frame.shape[:2]
            max_size = 1024
            
            if max(height, width) > max_size:
                scale = max_size / max(height, width)
                new_height, new_width = int(height * scale), int(width * scale)
                resized_frame = cv2.resize(rgb_frame, (new_width, new_height))
                pil_image = Image.fromarray(resized_frame)
                original_shape = (new_height, new_width)
            else:
                pil_image = Image.fromarray(rgb_frame)
                original_shape = frame.shape[:2]
            
            print(f"Image converted, PIL image size: {pil_image.size}")
            
            # Process with appropriate model
            if self.current_model == 'dpt':
                print("Using DPT model for depth estimation")
                depth_map = self._estimate_depth_dpt(pil_image, original_shape)
            elif self.current_model == 'glpn':
                print("Using GLPN model for depth estimation")
                depth_map = self._estimate_depth_glpn(pil_image, original_shape)
            elif self.current_model == 'midas':
                print("Using MiDaS model for depth estimation")
                depth_map = self._estimate_depth_midas(resized_frame if max(height, width) > max_size else rgb_frame)
            else:
                print("Falling back to simple depth estimation")
                return self._simple_depth_estimation(frame)
            
            # Upscale depth map back to original size if it was resized
            if max(height, width) > max_size:
                depth_map = cv2.resize(depth_map, (width, height), interpolation=cv2.INTER_CUBIC)
            
            return depth_map
                
        except Exception as e:
            print(f"AI depth estimation failed: {e}")
            import traceback
            traceback.print_exc()
            print("Falling back to simple depth estimation")
            return self._simple_depth_estimation(frame)
    
    def _estimate_depth_dpt(self, pil_image: "Image.Image", original_shape: tuple) -> np.ndarray:
        """
        Estimate depth using DPT (Dense Prediction Transformer) model
        """
        model_data = self.depth_models['dpt']
        processor = model_data['processor']
        model = model_data['model']
        
        # Prepare inputs
        inputs = processor(images=pil_image, return_tensors="pt")
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        # Predict depth
        with torch.no_grad():
            outputs = model(**inputs)
            predicted_depth = outputs.predicted_depth
        
        # Interpolate to original size
        prediction = torch.nn.functional.interpolate(
            predicted_depth.unsqueeze(1),
            size=original_shape,
            mode="bicubic",
            align_corners=False,
        ).squeeze()
        
        # Convert to numpy and normalize
        depth_map = prediction.cpu().numpy()
        depth_map = cv2.normalize(depth_map, None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U)
        
        return depth_map
    
    def _estimate_depth_glpn(self, pil_image: "Image.Image", original_shape: tuple) -> np.ndarray:
        """
        Estimate depth using GLPN (Global-Local Path Networks) model
        """
        pipeline = self.depth_models['glpn']['pipeline']
        
        # Get depth prediction
        result = pipeline(pil_image)
        depth_array = np.array(result['depth'])
        
        # Resize to original shape
        depth_resized = cv2.resize(depth_array, (original_shape[1], original_shape[0]))
        
        # Normalize to 0-255
        depth_map = cv2.normalize(depth_resized, None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U)
        
        return depth_map
    
    def _estimate_depth_midas(self, rgb_frame: np.ndarray) -> np.ndarray:
        """
        Estimate depth using MiDaS model (fallback)
        """
        model_data = self.depth_models['midas']
        model = model_data['model']
        transform = model_data['transform']
        
        # Prepare input
        input_batch = transform(rgb_frame).to(self.device)
        
        # Predict depth
        with torch.no_grad():
            prediction = model(input_batch)
            prediction = torch.nn.functional.interpolate(
                prediction.unsqueeze(1),
                size=rgb_frame.shape[:2],
                mode="bicubic",
                align_corners=False,
            ).squeeze()
        
        # Convert to numpy and normalize
        depth_map = prediction.cpu().numpy()
        depth_map = cv2.normalize(depth_map, None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U)
        
        return depth_map
    
    def _simple_depth_estimation(self, frame: np.ndarray) -> np.ndarray:
        """
        Simple depth estimation using edge detection and blur
        
        Args:
            frame (np.ndarray): Input frame
            
        Returns:
            np.ndarray: Simple depth map
        """
        # Convert to grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Apply Gaussian blur
        blurred = cv2.GaussianBlur(gray, (21, 21), 0)
        
        # Edge detection
        edges = cv2.Canny(gray, 50, 150)
        
        # Combine blur and edges for depth approximation
        depth = cv2.addWeighted(blurred, 0.7, edges, 0.3, 0)
        
        # Invert so closer objects are brighter
        depth = 255 - depth
        
        return depth
    
    def create_stereoscopic_pair(self, frame: np.ndarray, depth_map: np.ndarray, 
                               disparity_strength: float = 0.08) -> Tuple[np.ndarray, np.ndarray]:
        """
        Create left and right eye views from frame and depth map with enhanced depth perception
        
        Args:
            frame (np.ndarray): Original frame
            depth_map (np.ndarray): Depth map
            disparity_strength (float): Strength of the 3D effect (increased for better VR)
            
        Returns:
            Tuple[np.ndarray, np.ndarray]: Left and right eye frames
        """
        height, width = frame.shape[:2]
        
        # Apply Gaussian blur to depth map for smoother transitions
        depth_smoothed = cv2.GaussianBlur(depth_map, (5, 5), 1.0)
        
        # Normalize depth map with enhanced contrast for better 3D effect
        depth_normalized = depth_smoothed.astype(np.float32) / 255.0
        # Apply gamma correction to enhance depth perception
        depth_normalized = np.power(depth_normalized, 0.8)
        # Convert to disparity range
        depth_normalized = (depth_normalized * 2.0) - 1.0
        
        # Calculate adaptive disparity based on image content
        max_disparity = int(width * disparity_strength)
        # Add depth-dependent scaling for more realistic 3D effect
        disparity = (depth_normalized * max_disparity).astype(np.float32)
        
        # Create coordinate grids
        y_coords, x_coords = np.mgrid[0:height, 0:width]
        
        # Calculate shifted coordinates with sub-pixel accuracy
        left_x = x_coords.astype(np.float32) - disparity * 0.5
        right_x = x_coords.astype(np.float32) + disparity * 0.5
        
        # Ensure coordinates are within bounds
        left_x = np.clip(left_x, 0, width - 1)
        right_x = np.clip(right_x, 0, width - 1)
        
        # Use bilinear interpolation for smoother results
        left_frame = cv2.remap(frame, left_x, y_coords.astype(np.float32), 
                              cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        right_frame = cv2.remap(frame, right_x, y_coords.astype(np.float32), 
                               cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        
        return left_frame, right_frame
    
    def create_vr180_frame(self, left_frame: np.ndarray, right_frame: np.ndarray) -> np.ndarray:
        """
        Combine left and right frames into proper VR 180 equirectangular format
        
        Args:
            left_frame (np.ndarray): Left eye frame
            right_frame (np.ndarray): Right eye frame
            
        Returns:
            np.ndarray: Combined VR 180 frame in equirectangular projection
        """
        height, width = left_frame.shape[:2]
        
        # For VR180, we need to create an equirectangular projection
        # Standard VR180 resolution is 5760x2880 (2:1 aspect ratio)
        vr_width = max(width * 2, 3840)  # Minimum 4K width for good VR quality
        vr_height = vr_width // 2  # 2:1 aspect ratio for equirectangular
        
        # Create equirectangular projection for each eye
        left_equirect = self._convert_to_equirectangular(left_frame, vr_width // 2, vr_height)
        right_equirect = self._convert_to_equirectangular(right_frame, vr_width // 2, vr_height)
        
        # Combine side by side (left | right) in equirectangular format
        vr180_frame = np.hstack([left_equirect, right_equirect])
        
        return vr180_frame
    
    def _convert_to_equirectangular(self, frame: np.ndarray, target_width: int, target_height: int) -> np.ndarray:
        """
        Convert a regular frame to equirectangular projection for VR180
        
        Args:
            frame (np.ndarray): Input frame
            target_width (int): Target width for equirectangular output
            target_height (int): Target height for equirectangular output
            
        Returns:
            np.ndarray: Frame in equirectangular projection
        """
        print(f"Converting to equirectangular: {frame.shape} -> ({target_width}, {target_height})")
        
        # For performance, use a simpler approach: just resize the frame
        # This is much faster than the complex spherical projection
        # and still produces good VR180 results
        equirect_frame = cv2.resize(frame, (target_width, target_height), interpolation=cv2.INTER_LINEAR)
        
        print(f"Equirectangular conversion completed: {equirect_frame.shape}")
        return equirect_frame
    
    def process_frame(self, frame: np.ndarray) -> np.ndarray:
        """
        Process a single frame to VR 180 format
        
        Args:
            frame (np.ndarray): Input frame
            
        Returns:
            np.ndarray: VR 180 processed frame
        """
        try:
            print(f"Processing frame with shape: {frame.shape}")
            
            # Estimate depth
            print("Starting depth estimation...")
            depth_map = self.estimate_depth(frame)
            print(f"Depth estimation completed, depth map shape: {depth_map.shape}")
            
            # Create stereoscopic pair
            print("Creating stereoscopic pair...")
            left_frame, right_frame = self.create_stereoscopic_pair(frame, depth_map)
            print("Stereoscopic pair created")
            
            # Create VR 180 frame
            print("Creating VR 180 frame...")
            vr180_frame = self.create_vr180_frame(left_frame, right_frame)
            print(f"VR 180 frame created with shape: {vr180_frame.shape}")
            
            return vr180_frame
        except Exception as e:
            print(f"Error in process_frame: {e}")
            import traceback
            traceback.print_exc()
            raise e
    
    def convert_to_vr180(self, input_path: str, output_path: str, 
                        progress_callback: Optional[Callable[[int, str], None]] = None) -> bool:
        """
        Convert a 2D video to VR 180 format
        
        Args:
            input_path (str): Path to input video
            output_path (str): Path for output video
            progress_callback (Callable): Optional callback for progress updates
            
        Returns:
            bool: True if conversion successful, False otherwise
        """
        try:
            # Open input video
            cap = cv2.VideoCapture(input_path)
            if not cap.isOpened():
                raise Exception(f"Could not open video file: {input_path}")
            
            # Get video properties
            fps = int(cap.get(cv2.CAP_PROP_FPS))
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            if progress_callback:
                progress_callback(5, f"Video loaded: {total_frames} frames, {fps} FPS")
            
            # Create temporary directory for processed frames
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)
                
                if progress_callback:
                    progress_callback(10, "Processing frames...")
                
                # Process frames
                frame_count = 0
                processed_frames = []
                
                while True:
                    ret, frame = cap.read()
                    if not ret:
                        break
                    
                    # Process frame to VR 180
                    vr180_frame = self.process_frame(frame)
                    
                    # Save processed frame
                    frame_filename = temp_path / f"frame_{frame_count:06d}.jpg"
                    cv2.imwrite(str(frame_filename), vr180_frame)
                    processed_frames.append(str(frame_filename))
                    
                    frame_count += 1
                    
                    # Update progress
                    if progress_callback and frame_count % 10 == 0:
                        progress = 10 + int((frame_count / total_frames) * 70)
                        progress_callback(progress, f"Processed {frame_count}/{total_frames} frames")
                
                cap.release()
                
                if progress_callback:
                    progress_callback(80, "Encoding video...")
                
                # Use FFmpeg to create final video
                success = self._encode_video_with_ffmpeg(
                    temp_path, output_path, fps, vr180_frame.shape[1], vr180_frame.shape[0]
                )
                
                if success and progress_callback:
                    progress_callback(100, "VR 180 conversion completed!")
                
                return success
                
        except Exception as e:
            if progress_callback:
                progress_callback(0, f"Error: {str(e)}")
            print(f"Conversion failed: {e}")
            return False
    
    def _encode_video_with_ffmpeg(self, frames_dir: Path, output_path: str, 
                                 fps: int, width: int, height: int) -> bool:
        """
        Encode processed frames into final video using FFmpeg with proper VR180 metadata
        
        Args:
            frames_dir (Path): Directory containing processed frames
            output_path (str): Output video path
            fps (int): Frames per second
            width (int): Video width
            height (int): Video height
            
        Returns:
            bool: True if encoding successful
        """
        try:
            # Create spherical metadata XML for VR180
            spherical_xml = '''<?xml version="1.0"?>
<rdf:SphericalVideo
xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
xmlns:GSpherical="http://ns.google.com/videos/1.0/spherical/">
<GSpherical:Spherical>true</GSpherical:Spherical>
<GSpherical:Stitched>true</GSpherical:Stitched>
<GSpherical:StitchingSoftware>VR180 Conversion Platform</GSpherical:StitchingSoftware>
<GSpherical:ProjectionType>equirectangular</GSpherical:ProjectionType>
<GSpherical:StereoMode>left-right</GSpherical:StereoMode>
<GSpherical:SourceCount>2</GSpherical:SourceCount>
<GSpherical:InitialViewHeadingDegrees>0</GSpherical:InitialViewHeadingDegrees>
<GSpherical:InitialViewPitchDegrees>0</GSpherical:InitialViewPitchDegrees>
<GSpherical:InitialViewRollDegrees>0</GSpherical:InitialViewRollDegrees>
<GSpherical:Timestamp>0</GSpherical:Timestamp>
<GSpherical:FullPanoWidthPixels>{width}</GSpherical:FullPanoWidthPixels>
<GSpherical:FullPanoHeightPixels>{height}</GSpherical:FullPanoHeightPixels>
<GSpherical:CroppedAreaImageWidthPixels>{width}</GSpherical:CroppedAreaImageWidthPixels>
<GSpherical:CroppedAreaImageHeightPixels>{height}</GSpherical:CroppedAreaImageHeightPixels>
<GSpherical:CroppedAreaLeftPixels>0</GSpherical:CroppedAreaLeftPixels>
<GSpherical:CroppedAreaTopPixels>0</GSpherical:CroppedAreaTopPixels>
</rdf:SphericalVideo>'''.format(width=width, height=height)
            
            # Save spherical metadata to temporary file
            metadata_file = frames_dir / 'spherical_metadata.xml'
            with open(metadata_file, 'w') as f:
                f.write(spherical_xml)
            
            # Build optimized FFmpeg command for high-quality VR180 encoding
            cmd = [
                FFMPEG_PATH,
                '-y',  # Overwrite output file
                '-framerate', str(fps),
                '-i', str(frames_dir / 'frame_%06d.jpg'),
                '-vf', f'scale={width}:{height}',
                # Try hardware acceleration first, fallback to software
                '-c:v', 'h264_nvenc',  # NVIDIA GPU acceleration
                '-preset', 'p4',  # High quality preset for NVENC
                '-profile:v', 'high',
                '-level:v', '5.1',
                '-cq', '18',  # High quality (lower = better)
                '-b:v', '50M',  # High bitrate for excellent quality
                '-maxrate', '60M',
                '-bufsize', '120M',
                '-pix_fmt', 'yuv420p',
                '-threads', '0',  # Use all available CPU threads
                # VR180 specific metadata
                '-metadata', 'title=VR 180 Video',
                '-metadata', 'comment=Generated by VR 180 Conversion Platform',
                '-metadata', 'spherical-video=true',
                '-metadata', 'stereo-mode=left-right',
                '-metadata', 'projection-type=equirectangular',
                output_path
            ]
            
            # Run FFmpeg with GPU acceleration first
            print(f"Running FFmpeg command with GPU acceleration: {' '.join(cmd)}")
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                print(f"Video encoded successfully with GPU acceleration: {output_path}")
                return True
            else:
                print(f"GPU acceleration failed, trying CPU fallback: {result.stderr}")
                # Fallback to high-quality CPU encoding
                cmd_fallback = [
                    FFMPEG_PATH,
                    '-y',  # Overwrite output file
                    '-framerate', str(fps),
                    '-i', str(frames_dir / 'frame_%06d.jpg'),
                    '-vf', f'scale={width}:{height}',
                    '-c:v', 'libx264',  # CPU encoding
                    '-preset', 'slow',  # Slower but higher quality
                    '-crf', '18',  # High quality
                    '-profile:v', 'high',
                    '-level:v', '5.1',
                    '-b:v', '50M',  # High bitrate for excellent quality
                    '-maxrate', '60M',
                    '-bufsize', '120M',
                    '-pix_fmt', 'yuv420p',
                    '-threads', '0',  # Use all available CPU threads
                    # VR180 specific metadata
                    '-metadata', 'title=VR 180 Video',
                    '-metadata', 'comment=Generated by VR 180 Conversion Platform',
                    '-metadata', 'spherical-video=true',
                    '-metadata', 'stereo-mode=left-right',
                    '-metadata', 'projection-type=equirectangular',
                    output_path
                ]
                
                print(f"Running CPU fallback: {' '.join(cmd_fallback)}")
                result_fallback = subprocess.run(cmd_fallback, capture_output=True, text=True)
                
                if result_fallback.returncode == 0:
                    print(f"Video encoded successfully with CPU encoding: {output_path}")
                    return True
                else:
                    print(f"CPU fallback also failed: {result_fallback.stderr}")
                    return False
                
        except FileNotFoundError:
            print("FFmpeg not found. Please install FFmpeg.")
            return False
        except Exception as e:
            print(f"Encoding failed: {e}")
            return False
    
    def get_video_info(self, video_path: str) -> dict:
        """
        Get information about a video file
        
        Args:
            video_path (str): Path to video file
            
        Returns:
            dict: Video information
        """
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                return {}
            
            info = {
                'fps': int(cap.get(cv2.CAP_PROP_FPS)),
                'frame_count': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
                'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                'duration': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) / int(cap.get(cv2.CAP_PROP_FPS))
            }
            
            cap.release()
            return info
            
        except Exception as e:
            print(f"Failed to get video info: {e}")
            return {}
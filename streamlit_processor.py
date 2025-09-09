#!/usr/bin/env python3
"""
Streamlit-compatible VR180 Video Processor Wrapper
Handles session state, file management, and progress tracking for Streamlit deployment
"""

import streamlit as st
import os
import tempfile
import shutil
from pathlib import Path
from typing import Optional, Callable
import threading
import time
from backend.video_processor import VR180Processor


class StreamlitVR180Processor:
    """
    Streamlit-compatible wrapper for VR180Processor that handles:
    - Session state management
    - File upload/download handling
    - Progress tracking with Streamlit components
    - Thread-safe processing
    """
    
    def __init__(self):
        """
        Initialize the Streamlit processor wrapper
        """
        self.processor = None
        self.processing_thread = None
        self.is_processing = False
        
        # Initialize session state variables
        if 'processing_status' not in st.session_state:
            st.session_state.processing_status = 'idle'
        if 'processing_progress' not in st.session_state:
            st.session_state.processing_progress = 0
        if 'processing_message' not in st.session_state:
            st.session_state.processing_message = ''
        if 'output_file_path' not in st.session_state:
            st.session_state.output_file_path = None
        if 'temp_dir' not in st.session_state:
            st.session_state.temp_dir = None
    
    def initialize_processor(self, fast_mode: bool = False) -> None:
        """
        Initialize the VR180 processor with specified settings
        
        Args:
            fast_mode (bool): Whether to use fast processing mode
        """
        if self.processor is None:
            with st.spinner('Initializing VR180 processor...'):
                self.processor = VR180Processor(fast_mode=fast_mode)
    
    def create_temp_directory(self) -> str:
        """
        Create a temporary directory for processing files
        
        Returns:
            str: Path to temporary directory
        """
        if st.session_state.temp_dir is None:
            st.session_state.temp_dir = tempfile.mkdtemp(prefix='streamlit_vr180_')
        return st.session_state.temp_dir
    
    def cleanup_temp_directory(self) -> None:
        """
        Clean up temporary directory and files
        """
        if st.session_state.temp_dir and os.path.exists(st.session_state.temp_dir):
            try:
                shutil.rmtree(st.session_state.temp_dir)
                st.session_state.temp_dir = None
                st.session_state.output_file_path = None
            except Exception as e:
                st.error(f"Error cleaning up temporary files: {e}")
    
    def save_uploaded_file(self, uploaded_file) -> str:
        """
        Save uploaded file to temporary directory
        
        Args:
            uploaded_file: Streamlit uploaded file object
            
        Returns:
            str: Path to saved file
        """
        temp_dir = self.create_temp_directory()
        input_path = os.path.join(temp_dir, uploaded_file.name)
        
        with open(input_path, 'wb') as f:
            f.write(uploaded_file.getbuffer())
        
        return input_path
    
    def progress_callback(self, progress: int, message: str) -> None:
        """
        Callback function for updating processing progress
        
        Args:
            progress (int): Progress percentage (0-100)
            message (str): Status message
        """
        st.session_state.processing_progress = progress
        st.session_state.processing_message = message
    
    def process_video_async(self, input_path: str, output_filename: str, 
                           disparity_strength: float = 0.08) -> None:
        """
        Process video asynchronously in a separate thread
        
        Args:
            input_path (str): Path to input video
            output_filename (str): Name for output file
            disparity_strength (float): Strength of 3D effect
        """
        def processing_thread():
            try:
                st.session_state.processing_status = 'processing'
                temp_dir = self.create_temp_directory()
                output_path = os.path.join(temp_dir, output_filename)
                
                # Set disparity strength if processor supports it
                if hasattr(self.processor, 'disparity_strength'):
                    self.processor.disparity_strength = disparity_strength
                
                # Process the video
                success = self.processor.convert_to_vr180(
                    input_path=input_path,
                    output_path=output_path,
                    progress_callback=self.progress_callback
                )
                
                if success:
                    st.session_state.output_file_path = output_path
                    st.session_state.processing_status = 'completed'
                    st.session_state.processing_message = 'VR180 conversion completed successfully!'
                else:
                    st.session_state.processing_status = 'error'
                    st.session_state.processing_message = 'VR180 conversion failed'
                    
            except Exception as e:
                st.session_state.processing_status = 'error'
                st.session_state.processing_message = f'Error during processing: {str(e)}'
            finally:
                self.is_processing = False
        
        if not self.is_processing:
            self.is_processing = True
            st.session_state.processing_status = 'starting'
            st.session_state.processing_progress = 0
            
            self.processing_thread = threading.Thread(target=processing_thread)
            self.processing_thread.daemon = True
            self.processing_thread.start()
    
    def get_processing_status(self) -> dict:
        """
        Get current processing status and progress
        
        Returns:
            dict: Status information including progress, message, and completion status
        """
        return {
            'status': st.session_state.processing_status,
            'progress': st.session_state.processing_progress,
            'message': st.session_state.processing_message,
            'is_complete': st.session_state.processing_status == 'completed',
            'has_error': st.session_state.processing_status == 'error',
            'output_path': st.session_state.output_file_path
        }
    
    def reset_processing_state(self) -> None:
        """
        Reset processing state for new conversion
        """
        st.session_state.processing_status = 'idle'
        st.session_state.processing_progress = 0
        st.session_state.processing_message = ''
        st.session_state.output_file_path = None
        self.is_processing = False
    
    def get_video_info(self, video_path: str) -> dict:
        """
        Get video information using the processor
        
        Args:
            video_path (str): Path to video file
            
        Returns:
            dict: Video information
        """
        if self.processor:
            return self.processor.get_video_info(video_path)
        return {}
    
    def is_processing_active(self) -> bool:
        """
        Check if processing is currently active
        
        Returns:
            bool: True if processing is active
        """
        return (self.is_processing or 
                st.session_state.processing_status in ['starting', 'processing'])
    
    def get_output_file_data(self) -> Optional[bytes]:
        """
        Get processed video file data for download
        
        Returns:
            bytes: File data if available, None otherwise
        """
        if (st.session_state.output_file_path and 
            os.path.exists(st.session_state.output_file_path)):
            try:
                with open(st.session_state.output_file_path, 'rb') as f:
                    return f.read()
            except Exception as e:
                st.error(f"Error reading output file: {e}")
        return None
    
    def __del__(self):
        """
        Cleanup when object is destroyed
        """
        self.cleanup_temp_directory()
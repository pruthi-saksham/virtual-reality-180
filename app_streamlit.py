#!/usr/bin/env python3
"""
VR180 Video Conversion Platform - Streamlit Interface

A modern Streamlit web application for converting regular videos to VR180 format
with AI-powered depth estimation and real-time progress tracking.

Author: VR180 Platform Team
Date: 2024
"""

import streamlit as st
import os
import sys
import tempfile
import uuid
from pathlib import Path
import time
from typing import Optional, Tuple

# Add backend to Python path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

try:
    from streamlit_processor import StreamlitVR180Processor
except ImportError as e:
    st.error(f"Failed to import backend modules: {e}")
    st.stop()

# Configure Streamlit page
st.set_page_config(
    page_title="VR180 Video Converter",
    page_icon="🎥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
.main-header {
    text-align: center;
    padding: 2rem 0;
    background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
    color: white;
    border-radius: 10px;
    margin-bottom: 2rem;
}
.upload-section {
    border: 2px dashed #cccccc;
    border-radius: 10px;
    padding: 2rem;
    text-align: center;
    margin: 1rem 0;
}
.processing-status {
    padding: 1rem;
    border-radius: 5px;
    margin: 1rem 0;
}
.success-status {
    background-color: #d4edda;
    border: 1px solid #c3e6cb;
    color: #155724;
}
.error-status {
    background-color: #f8d7da;
    border: 1px solid #f5c6cb;
    color: #721c24;
}
.info-status {
    background-color: #d1ecf1;
    border: 1px solid #bee5eb;
    color: #0c5460;
}
</style>
""", unsafe_allow_html=True)

def initialize_session_state():
    """
    Initialize Streamlit session state variables for the application.
    """
    if 'streamlit_processor' not in st.session_state:
        st.session_state.streamlit_processor = StreamlitVR180Processor()
    if 'processing_status' not in st.session_state:
        st.session_state.processing_status = None
    if 'processed_video_path' not in st.session_state:
        st.session_state.processed_video_path = None
    if 'upload_key' not in st.session_state:
        st.session_state.upload_key = 0
    if 'original_filename' not in st.session_state:
        st.session_state.original_filename = None

def create_directories():
    """
    Create necessary directories for file uploads and processing.
    """
    directories = ['uploads', 'processed', 'static']
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)

def save_uploaded_file(uploaded_file) -> Optional[str]:
    """
    Save uploaded file to the uploads directory.
    
    Args:
        uploaded_file: Streamlit uploaded file object
        
    Returns:
        str: Path to saved file or None if failed
    """
    try:
        # Generate unique filename
        file_id = str(uuid.uuid4())
        file_extension = Path(uploaded_file.name).suffix
        filename = f"{file_id}_{uploaded_file.name}"
        file_path = Path("uploads") / filename
        
        # Save file
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
            
        return str(file_path)
    except Exception as e:
        st.error(f"Failed to save uploaded file: {e}")
        return None

def display_processing_status():
    """
    Display current processing status and progress
    """
    processor = st.session_state.streamlit_processor
    status_info = processor.get_processing_status()
    
    if status_info['status'] != 'idle':
        # Show progress bar
        progress_bar = st.progress(status_info['progress'] / 100)
        
        # Show status message
        if status_info['message']:
            st.info(status_info['message'])
        
        # Handle completion
        if status_info['is_complete']:
            st.success("✅ VR180 conversion completed successfully!")
            
            # Provide download button
            file_data = processor.get_output_file_data()
            if file_data:
                st.download_button(
                    label="📥 Download VR180 Video",
                    data=file_data,
                    file_name=f"vr180_{st.session_state.get('original_filename', 'video.mp4')}",
                    mime="video/mp4",
                    key="download_processed"
                )
            
            # Reset button
            if st.button("🔄 Process Another Video", key="reset_processing"):
                processor.reset_processing_state()
                processor.cleanup_temp_directory()
                st.rerun()
        
        # Handle errors
        elif status_info['has_error']:
            st.error(f"❌ Processing failed: {status_info['message']}")
            if st.button("🔄 Try Again", key="retry_processing"):
                processor.reset_processing_state()
                st.rerun()
        
        # Auto-refresh during processing
        elif processor.is_processing_active():
            time.sleep(1)
            st.rerun()

def main():
    """
    Main Streamlit application function.
    """
    # Initialize session state and create directories
    initialize_session_state()
    create_directories()
    
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🎥 VR180 Video Converter</h1>
        <p>Transform your regular videos into immersive VR180 experiences with AI-powered depth estimation</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar configuration
    with st.sidebar:
        st.header("⚙️ Processing Settings")
        
        # Processing mode selection
        processing_mode = st.radio(
            "Processing Mode",
            ["AI Mode (High Quality)", "Fast Mode (Quick Processing)"],
            help="AI Mode uses advanced depth estimation for better quality, Fast Mode processes quickly with basic conversion"
        )
        fast_mode = processing_mode == "Fast Mode (Quick Processing)"
        
        # Advanced settings
        with st.expander("Advanced Settings"):
            st.info("Advanced settings are configured automatically based on your video")
            st.write("• **Resolution**: Auto-detected")
            st.write("• **Bitrate**: 50 Mbps (High Quality)")
            st.write("• **Encoding**: H.264 with hardware acceleration")
            st.write("• **Audio**: Preserved from original")
        
        # System information
        with st.expander("System Info"):
            st.write(f"• **Python**: {sys.version.split()[0]}")
            st.write(f"• **Platform**: {sys.platform}")
            try:
                import torch
                cuda_available = torch.cuda.is_available()
                st.write(f"• **CUDA**: {'Available' if cuda_available else 'Not Available'}")
                if cuda_available:
                    st.write(f"• **GPU**: {torch.cuda.get_device_name(0)}")
            except ImportError:
                st.write("• **CUDA**: PyTorch not available")
    
    # Main content area
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.header("📁 Upload Video")
        
        # File uploader
        uploaded_file = st.file_uploader(
            "Choose a video file",
            type=['mp4', 'avi', 'mov', 'mkv', 'webm'],
            help="Supported formats: MP4, AVI, MOV, MKV, WEBM (Max size: 500MB)",
            key=f"uploader_{st.session_state.upload_key}"
        )
        
        if uploaded_file is not None:
            # Display file information
            st.success(f"✅ File uploaded: {uploaded_file.name}")
            st.write(f"**File size**: {uploaded_file.size / (1024*1024):.2f} MB")
            
            # Validate file
            if uploaded_file.size > 500 * 1024 * 1024:  # 500MB limit
                st.error("❌ File size exceeds 500MB limit. Please upload a smaller file.")
                return
            
            # Process video button
            processor = st.session_state.streamlit_processor
            
            if not processor.is_processing_active():
                if st.button("🚀 Convert to VR180", type="primary", use_container_width=True):
                    if uploaded_file is not None:
                        # Initialize processor
                        processor.initialize_processor(fast_mode=fast_mode)
                        
                        # Save uploaded file
                        input_path = processor.save_uploaded_file(uploaded_file)
                        st.session_state.original_filename = uploaded_file.name
                        
                        # Start processing
                        output_filename = f"vr180_{uploaded_file.name}"
                        processor.process_video_async(
                            input_path=input_path,
                            output_filename=output_filename,
                            disparity_strength=1.0
                        )
                        
                        st.rerun()
                    else:
                        st.warning("Please upload a video file first.")
            
            # Display processing status
            display_processing_status()
    
    with col2:
        st.header("ℹ️ About VR180")
        
        st.markdown("""
        **VR180** is a video format that captures immersive content viewable in VR headsets and regular screens.
        
        **Features:**
        • 🎯 **AI Depth Estimation**: Advanced neural networks create realistic depth
        • ⚡ **GPU Acceleration**: Fast processing with CUDA support
        • 🎬 **High Quality**: 50Mbps bitrate for crisp visuals
        • 📱 **Universal Compatibility**: Works on all VR platforms
        
        **Supported Devices:**
        • Meta Quest/Oculus
        • HTC Vive
        • PlayStation VR
        • Google Cardboard
        • YouTube VR
        """)
        
        # Processing tips
        with st.expander("💡 Processing Tips"):
            st.markdown("""
            **For best results:**
            • Use videos with clear depth variation
            • Avoid extremely fast motion
            • Ensure good lighting conditions
            • Keep file size under 500MB
            • Use 1080p or higher resolution
            """)
        
        # Reset button
        if st.button("🔄 Reset Application", use_container_width=True):
            # Clear session state
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.session_state.upload_key += 1
            st.rerun()
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #666; padding: 1rem;">
        <p>🚀 <strong>VR180 Video Conversion Platform</strong> | Built with Streamlit & AI</p>
        <p>Transform your videos into immersive VR experiences</p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
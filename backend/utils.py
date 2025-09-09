#!/usr/bin/env python3
"""
Utility functions for the VR 180 Conversion Platform
Provides file handling, validation, and helper functions
"""

import os
import mimetypes
from pathlib import Path
from typing import Set, Union

# Set FFmpeg path
FFMPEG_PATH = r"d:\task\ffmpeg_bin\bin\ffmpeg.exe"


def allowed_file(filename: str, allowed_extensions: Set[str]) -> bool:
    """
    Check if a file has an allowed extension
    
    Args:
        filename (str): Name of the file to check
        allowed_extensions (Set[str]): Set of allowed file extensions
        
    Returns:
        bool: True if file extension is allowed, False otherwise
    """
    if not filename or '.' not in filename:
        return False
    
    extension = filename.rsplit('.', 1)[1].lower()
    return extension in allowed_extensions


def get_file_size(file_path: Union[str, Path]) -> int:
    """
    Get the size of a file in bytes
    
    Args:
        file_path (Union[str, Path]): Path to the file
        
    Returns:
        int: File size in bytes, 0 if file doesn't exist
    """
    try:
        return os.path.getsize(file_path)
    except (OSError, FileNotFoundError):
        return 0


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format
    
    Args:
        size_bytes (int): Size in bytes
        
    Returns:
        str: Formatted size string (e.g., "1.5 MB")
    """
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    size = float(size_bytes)
    
    while size >= 1024.0 and i < len(size_names) - 1:
        size /= 1024.0
        i += 1
    
    return f"{size:.1f} {size_names[i]}"


def get_video_mime_type(file_path: Union[str, Path]) -> str:
    """
    Get the MIME type of a video file
    
    Args:
        file_path (Union[str, Path]): Path to the video file
        
    Returns:
        str: MIME type of the file
    """
    mime_type, _ = mimetypes.guess_type(str(file_path))
    return mime_type or 'application/octet-stream'


def is_video_file(file_path: Union[str, Path]) -> bool:
    """
    Check if a file is a video file based on its MIME type
    
    Args:
        file_path (Union[str, Path]): Path to the file
        
    Returns:
        bool: True if file is a video, False otherwise
    """
    mime_type = get_video_mime_type(file_path)
    return mime_type.startswith('video/')


def clean_filename(filename: str) -> str:
    """
    Clean a filename by removing or replacing invalid characters
    
    Args:
        filename (str): Original filename
        
    Returns:
        str: Cleaned filename safe for filesystem
    """
    # Characters to remove or replace
    invalid_chars = '<>:"/\\|?*'
    
    # Replace invalid characters with underscores
    cleaned = ''.join('_' if c in invalid_chars else c for c in filename)
    
    # Remove multiple consecutive underscores
    while '__' in cleaned:
        cleaned = cleaned.replace('__', '_')
    
    # Remove leading/trailing underscores and dots
    cleaned = cleaned.strip('_.')
    
    # Ensure filename is not empty
    if not cleaned:
        cleaned = 'unnamed_file'
    
    return cleaned


def ensure_directory_exists(directory_path: Union[str, Path]) -> bool:
    """
    Ensure a directory exists, create it if it doesn't
    
    Args:
        directory_path (Union[str, Path]): Path to the directory
        
    Returns:
        bool: True if directory exists or was created successfully
    """
    try:
        Path(directory_path).mkdir(parents=True, exist_ok=True)
        return True
    except (OSError, PermissionError) as e:
        print(f"Failed to create directory {directory_path}: {e}")
        return False


def get_file_extension(filename: str) -> str:
    """
    Get the file extension from a filename
    
    Args:
        filename (str): Name of the file
        
    Returns:
        str: File extension (without the dot), empty string if no extension
    """
    if '.' not in filename:
        return ''
    
    return filename.rsplit('.', 1)[1].lower()


def validate_video_file(file_path: Union[str, Path]) -> dict:
    """
    Validate a video file and return information about it
    
    Args:
        file_path (Union[str, Path]): Path to the video file
        
    Returns:
        dict: Validation result with 'valid' boolean and 'info' dict
    """
    result = {
        'valid': False,
        'info': {},
        'errors': []
    }
    
    file_path = Path(file_path)
    
    # Check if file exists
    if not file_path.exists():
        result['errors'].append('File does not exist')
        return result
    
    # Check if it's a file (not directory)
    if not file_path.is_file():
        result['errors'].append('Path is not a file')
        return result
    
    # Check file size
    file_size = get_file_size(file_path)
    if file_size == 0:
        result['errors'].append('File is empty')
        return result
    
    # Check if it's a video file
    if not is_video_file(file_path):
        result['errors'].append('File is not a video')
        return result
    
    # If all checks pass
    result['valid'] = True
    result['info'] = {
        'filename': file_path.name,
        'size_bytes': file_size,
        'size_formatted': format_file_size(file_size),
        'extension': get_file_extension(file_path.name),
        'mime_type': get_video_mime_type(file_path)
    }
    
    return result


def cleanup_old_files(directory: Union[str, Path], max_age_hours: int = 24) -> int:
    """
    Clean up old files in a directory
    
    Args:
        directory (Union[str, Path]): Directory to clean up
        max_age_hours (int): Maximum age of files to keep in hours
        
    Returns:
        int: Number of files deleted
    """
    import time
    
    directory = Path(directory)
    if not directory.exists():
        return 0
    
    current_time = time.time()
    max_age_seconds = max_age_hours * 3600
    deleted_count = 0
    
    try:
        for file_path in directory.iterdir():
            if file_path.is_file():
                file_age = current_time - file_path.stat().st_mtime
                if file_age > max_age_seconds:
                    try:
                        file_path.unlink()
                        deleted_count += 1
                        print(f"Deleted old file: {file_path.name}")
                    except OSError as e:
                        print(f"Failed to delete {file_path.name}: {e}")
    
    except OSError as e:
        print(f"Error cleaning up directory {directory}: {e}")
    
    return deleted_count


def get_available_disk_space(path: Union[str, Path]) -> int:
    """
    Get available disk space for a given path
    
    Args:
        path (Union[str, Path]): Path to check disk space for
        
    Returns:
        int: Available disk space in bytes
    """
    try:
        import shutil
        _, _, free_bytes = shutil.disk_usage(path)
        return free_bytes
    except OSError:
        return 0


def check_system_requirements() -> dict:
    """
    Check if system meets requirements for video processing
    
    Returns:
        dict: System requirements check results
    """
    import subprocess
    import sys
    
    requirements = {
        'python_version': sys.version_info >= (3, 8),
        'ffmpeg_available': False,
        'opencv_available': False,
        'torch_available': False,
        'disk_space_gb': 0
    }
    
    # Check FFmpeg
    try:
        subprocess.run([FFMPEG_PATH, '-version'], 
                      capture_output=True, check=True)
        requirements['ffmpeg_available'] = True
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    
    # Check OpenCV
    try:
        import cv2
        requirements['opencv_available'] = True
    except ImportError:
        pass
    
    # Check PyTorch
    try:
        import torch
        requirements['torch_available'] = True
    except ImportError:
        pass
    
    # Check disk space
    try:
        free_space = get_available_disk_space('.')
        requirements['disk_space_gb'] = free_space / (1024**3)
    except:
        pass
    
    return requirements


def log_processing_stats(job_id: str, input_file: str, output_file: str, 
                        processing_time: float, success: bool) -> None:
    """
    Log processing statistics for monitoring and debugging
    
    Args:
        job_id (str): Job identifier
        input_file (str): Input file path
        output_file (str): Output file path
        processing_time (float): Processing time in seconds
        success (bool): Whether processing was successful
    """
    import datetime
    
    timestamp = datetime.datetime.now().isoformat()
    input_size = get_file_size(input_file)
    output_size = get_file_size(output_file) if success else 0
    
    log_entry = {
        'timestamp': timestamp,
        'job_id': job_id,
        'input_file': Path(input_file).name,
        'input_size_mb': input_size / (1024**2),
        'output_size_mb': output_size / (1024**2),
        'processing_time_seconds': processing_time,
        'success': success,
        'compression_ratio': output_size / input_size if input_size > 0 else 0
    }
    
    # In a production environment, you might want to log this to a file or database
    print(f"Processing stats: {log_entry}")
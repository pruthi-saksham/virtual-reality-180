#!/usr/bin/env python3
"""
VR180 Video Conversion Platform - Production Runner

This script starts the VR180 platform with production-ready configurations,
including proper logging, error handling, and environment setup.

Author: [Your Name]
Date: 2024
"""

import os
import sys
import logging
from pathlib import Path

# Add backend to Python path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

def setup_logging():
    """
    Configure logging for production deployment.
    """
    log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
    log_file = os.getenv('LOG_FILE', 'vr180_platform.log')
    
    # Create logs directory if it doesn't exist
    log_dir = Path('logs')
    log_dir.mkdir(exist_ok=True)
    
    # Configure logging format
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # Setup file and console handlers
    logging.basicConfig(
        level=getattr(logging, log_level),
        format=log_format,
        handlers=[
            logging.FileHandler(log_dir / log_file),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    logger = logging.getLogger(__name__)
    logger.info(f"Logging configured - Level: {log_level}, File: {log_file}")
    return logger

def setup_directories():
    """
    Create necessary directories for the application.
    """
    directories = ['uploads', 'processed', 'static', 'logs']
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        
    logger = logging.getLogger(__name__)
    logger.info(f"Created directories: {', '.join(directories)}")

def check_dependencies():
    """
    Verify that all required dependencies are available.
    """
    logger = logging.getLogger(__name__)
    
    # Check Python version
    if sys.version_info < (3, 8):
        logger.error(f"Python 3.8+ required, found {sys.version}")
        sys.exit(1)
    
    # Check required packages
    required_packages = [
        'fastapi',
        'uvicorn',
        'opencv-python',
        'numpy',
        'pillow'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        logger.error(f"Missing required packages: {', '.join(missing_packages)}")
        logger.error("Please run: pip install -r requirements.txt")
        sys.exit(1)
    
    # Check FFmpeg availability
    import shutil
    if not shutil.which('ffmpeg'):
        logger.warning("FFmpeg not found in PATH - video encoding may fail")
        logger.warning("Please install FFmpeg for full functionality")
    
    logger.info("All dependencies verified successfully")

def load_environment():
    """
    Load environment variables from .env file if it exists.
    """
    env_file = Path('.env')
    if env_file.exists():
        logger = logging.getLogger(__name__)
        logger.info("Loading environment variables from .env file")
        
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ.setdefault(key.strip(), value.strip())

def main():
    """
    Main application entry point.
    """
    # Setup logging first
    logger = setup_logging()
    logger.info("Starting VR180 Video Conversion Platform")
    
    try:
        # Load environment configuration
        load_environment()
        
        # Setup application directories
        setup_directories()
        
        # Check dependencies
        check_dependencies()
        
        # Import and configure the FastAPI app
        from app import app
        
        # Get configuration from environment
        host = os.getenv('HOST', '0.0.0.0')
        port = int(os.getenv('PORT', 5000))
        debug = os.getenv('DEBUG', 'false').lower() == 'true'
        workers = int(os.getenv('WORKERS', 1))
        
        logger.info(f"Configuration - Host: {host}, Port: {port}, Debug: {debug}, Workers: {workers}")
        
        # Start the server
        import uvicorn
        
        if debug:
            # Development mode with auto-reload
            logger.info("Starting in development mode with auto-reload")
            uvicorn.run(
                "app:app",
                host=host,
                port=port,
                reload=True,
                log_level="debug" if debug else "info"
            )
        else:
            # Production mode
            logger.info("Starting in production mode")
            uvicorn.run(
                app,
                host=host,
                port=port,
                workers=workers,
                log_level="info",
                access_log=True
            )
            
    except KeyboardInterrupt:
        logger.info("Received shutdown signal, stopping server...")
    except Exception as e:
        logger.error(f"Failed to start server: {str(e)}")
        logger.exception("Full error traceback:")
        sys.exit(1)
    finally:
        logger.info("VR180 Platform shutdown complete")

if __name__ == "__main__":
    main()
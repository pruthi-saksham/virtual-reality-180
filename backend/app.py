#!/usr/bin/env python3
"""
VR 180 Conversion Platform - FastAPI Application
Handles video upload, processing, and conversion to VR 180 format
"""

import os
import uuid
import json
import asyncio
import threading
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

from fastapi import FastAPI, File, UploadFile, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from video_processor import VR180Processor
from utils import allowed_file, get_file_size, format_file_size

# Initialize FastAPI app
app = FastAPI(
    title="VR 180 Conversion Platform",
    description="Convert 2D videos to immersive VR 180 format using AI depth estimation",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
UPLOAD_FOLDER = Path('../uploads')
PROCESSED_FOLDER = Path('../processed')
STATIC_FOLDER = Path('../static')
FRONTEND_FOLDER = Path('../frontend')
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'webm'}

# Ensure directories exist
UPLOAD_FOLDER.mkdir(exist_ok=True)
PROCESSED_FOLDER.mkdir(exist_ok=True)
STATIC_FOLDER.mkdir(exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory=str(STATIC_FOLDER)), name="static")

# Global storage for processing jobs and WebSocket connections
processing_jobs: Dict[str, dict] = {}
active_connections: Dict[str, WebSocket] = {}
vr_processor = VR180Processor(fast_mode=False)  # Enable AI mode for best video quality

# Pydantic models for request/response
class JobStatus(BaseModel):
    """Model for job status response"""
    job_id: str
    status: str
    progress: int
    message: str
    created_at: str
    output_file: Optional[str] = None
    download_url: Optional[str] = None

class UploadResponse(BaseModel):
    """Model for upload response"""
    success: bool
    job_id: str
    message: str
    filename: str
    file_size: str

class ProcessingUpdate(BaseModel):
    """Model for WebSocket processing updates"""
    job_id: str
    status: str
    progress: int
    message: str
    download_url: Optional[str] = None


async def broadcast_update(job_id: str, update: ProcessingUpdate):
    """
    Broadcast processing update to all connected WebSocket clients
    
    Args:
        job_id (str): Job identifier
        update (ProcessingUpdate): Update data to broadcast
    """
    message = update.dict()
    disconnected_clients = []
    
    for client_id, websocket in active_connections.items():
        try:
            await websocket.send_json(message)
        except Exception:
            disconnected_clients.append(client_id)
    
    # Clean up disconnected clients
    for client_id in disconnected_clients:
        active_connections.pop(client_id, None)


def process_video_async(job_id: str, input_path: str, output_path: str):
    """
    Process video asynchronously and broadcast progress updates via WebSocket
    
    Args:
        job_id (str): Unique job identifier
        input_path (str): Path to input video file
        output_path (str): Path for output VR 180 video
    """
    try:
        processing_jobs[job_id]['status'] = 'processing'
        processing_jobs[job_id]['progress'] = 0
        
        # Create async callback for progress updates
        def progress_callback(progress: int, message: str):
            processing_jobs[job_id]['progress'] = progress
            processing_jobs[job_id]['message'] = message
            
            update = ProcessingUpdate(
                job_id=job_id,
                status='processing',
                progress=progress,
                message=message
            )
            
            # Schedule the broadcast in the event loop
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(broadcast_update(job_id, update))
            loop.close()
        
        # Start processing
        success = vr_processor.convert_to_vr180(
            input_path, 
            output_path, 
            progress_callback=progress_callback
        )
        
        if success:
            processing_jobs[job_id]['status'] = 'completed'
            processing_jobs[job_id]['progress'] = 100
            processing_jobs[job_id]['output_file'] = output_path
            
            update = ProcessingUpdate(
                job_id=job_id,
                status='completed',
                progress=100,
                message='VR 180 conversion completed successfully!',
                download_url=f'/api/download/{job_id}'
            )
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(broadcast_update(job_id, update))
            loop.close()
        else:
            raise Exception("Video processing failed")
            
    except Exception as e:
        processing_jobs[job_id]['status'] = 'failed'
        processing_jobs[job_id]['message'] = f'Processing failed: {str(e)}'
        
        update = ProcessingUpdate(
            job_id=job_id,
            status='failed',
            progress=0,
            message=f'Processing failed: {str(e)}'
        )
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(broadcast_update(job_id, update))
        loop.close()


@app.get("/", response_class=HTMLResponse)
async def index():
    """
    Serve the main application page
    
    Returns:
        HTMLResponse: The main HTML page
    """
    try:
        with open(FRONTEND_FOLDER / 'index.html', 'r', encoding='utf-8') as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Frontend not found")


@app.post("/api/upload", response_model=UploadResponse)
async def upload_video(file: UploadFile = File(...)):
    """
    Upload a video file for VR 180 conversion
    
    Args:
        file (UploadFile): The uploaded video file
        
    Returns:
        UploadResponse: Upload result with job ID
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file selected")
    
    if not allowed_file(file.filename, ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    try:
        # Generate unique job ID and filename
        job_id = str(uuid.uuid4())
        filename = f"{job_id}_{file.filename}"
        file_path = UPLOAD_FOLDER / filename
        
        # Save uploaded file
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Get file size
        file_size = get_file_size(str(file_path))
        
        # Create processing job
        processing_jobs[job_id] = {
            'job_id': job_id,
            'status': 'uploaded',
            'progress': 0,
            'message': 'File uploaded successfully. Processing will start shortly...',
            'filename': file.filename,
            'file_path': str(file_path),
            'created_at': datetime.now().isoformat()
        }
        
        # Start processing in background thread
        output_filename = f"{job_id}_vr180.mp4"
        output_path = PROCESSED_FOLDER / output_filename
        
        thread = threading.Thread(
            target=process_video_async,
            args=(job_id, str(file_path), str(output_path))
        )
        thread.daemon = True
        thread.start()
        
        return UploadResponse(
            success=True,
            job_id=job_id,
            message="File uploaded successfully. Processing started.",
            filename=file.filename,
            file_size=format_file_size(file_size)
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@app.get("/api/status/{job_id}", response_model=JobStatus)
async def get_job_status(job_id: str):
    """
    Get the status of a processing job
    
    Args:
        job_id (str): The job identifier
        
    Returns:
        JobStatus: Current job status and progress
    """
    if job_id not in processing_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = processing_jobs[job_id]
    
    return JobStatus(
        job_id=job_id,
        status=job['status'],
        progress=job['progress'],
        message=job['message'],
        created_at=job['created_at'],
        output_file=job.get('output_file'),
        download_url=f'/api/download/{job_id}' if job['status'] == 'completed' else None
    )


@app.get("/api/download/{job_id}")
async def download_processed_video(job_id: str):
    """
    Download the processed VR 180 video
    
    Args:
        job_id (str): The job identifier
        
    Returns:
        FileResponse: The processed video file
    """
    if job_id not in processing_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = processing_jobs[job_id]
    
    if job['status'] != 'completed':
        raise HTTPException(status_code=400, detail="Job not completed yet")
    
    output_file = job.get('output_file')
    if not output_file or not os.path.exists(output_file):
        raise HTTPException(status_code=404, detail="Processed file not found")
    
    filename = f"{job['filename'].rsplit('.', 1)[0]}_vr180.mp4"
    
    return FileResponse(
        path=output_file,
        filename=filename,
        media_type='video/mp4'
    )


@app.get("/api/jobs")
async def list_jobs():
    """
    List all processing jobs
    
    Returns:
        dict: List of all jobs with their status
    """
    jobs_list = []
    for job_id, job in processing_jobs.items():
        jobs_list.append({
            'job_id': job_id,
            'status': job['status'],
            'progress': job['progress'],
            'filename': job['filename'],
            'created_at': job['created_at'],
            'download_url': f'/api/download/{job_id}' if job['status'] == 'completed' else None
        })
    
    return {'jobs': jobs_list}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time processing updates
    
    Args:
        websocket (WebSocket): The WebSocket connection
    """
    await websocket.accept()
    client_id = str(uuid.uuid4())
    active_connections[client_id] = websocket
    
    try:
        while True:
            # Keep connection alive and listen for client messages
            data = await websocket.receive_text()
            # Echo back for connection testing
            await websocket.send_json({"message": "Connection active", "client_id": client_id})
            
    except WebSocketDisconnect:
        active_connections.pop(client_id, None)
    except Exception as e:
        print(f"WebSocket error: {e}")
        active_connections.pop(client_id, None)


@app.get("/health")
async def health_check():
    """
    Health check endpoint
    
    Returns:
        dict: Application health status
    """
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "active_jobs": len(processing_jobs),
        "active_connections": len(active_connections)
    }


if __name__ == '__main__':
    import uvicorn
    print("Starting VR 180 Conversion Platform with FastAPI...")
    print(f"Upload folder: {UPLOAD_FOLDER.absolute()}")
    print(f"Processed folder: {PROCESSED_FOLDER.absolute()}")
    uvicorn.run(app, host="0.0.0.0", port=5000, reload=True)
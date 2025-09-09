# VR180 Platform Deployment Guide

This guide provides comprehensive instructions for deploying the VR180 Video Conversion Platform in various environments.

## Table of Contents

- [Quick Start](#quick-start)
- [Docker Deployment](#docker-deployment)
- [Local Development](#local-development)
- [Production Deployment](#production-deployment)
- [Cloud Deployment](#cloud-deployment)
- [Environment Configuration](#environment-configuration)
- [Troubleshooting](#troubleshooting)

## Quick Start

### Prerequisites

- Python 3.8+
- FFmpeg (for video processing)
- Docker (optional, for containerized deployment)
- NVIDIA GPU with CUDA support (optional, for AI acceleration)

### 1. Clone and Setup

```bash
# Clone the repository
git clone <repository-url>
cd vr180-platform

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Environment Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit .env file with your configuration
# Set FAST_MODE=false for AI mode with depth estimation
# Set CUDA_VISIBLE_DEVICES=0 if you have GPU
```

### 3. Run the Application

```bash
# Start the platform
python run.py

# Access at http://localhost:5000
```

## Docker Deployment

### Single Container

```bash
# Build the image
docker build -t vr180-platform .

# Run the container
docker run -p 5000:5000 \
  -v $(pwd)/uploads:/app/uploads \
  -v $(pwd)/processed:/app/processed \
  --env-file .env \
  vr180-platform
```

### Docker Compose (Recommended)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### GPU Support with Docker

```bash
# Install NVIDIA Container Toolkit first
# Then run with GPU support
docker run --gpus all -p 5000:5000 \
  -v $(pwd)/uploads:/app/uploads \
  -v $(pwd)/processed:/app/processed \
  --env-file .env \
  vr180-platform
```

## Local Development

### Setup Development Environment

```bash
# Install development dependencies
pip install -r requirements.txt
pip install pytest black flake8

# Set development environment
echo "DEBUG=true" >> .env
echo "LOG_LEVEL=DEBUG" >> .env

# Run in development mode
python run.py
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=backend

# Run specific test file
pytest tests/test_video_processor.py
```

### Code Quality

```bash
# Format code
black backend/

# Check linting
flake8 backend/

# Type checking (if mypy is installed)
mypy backend/
```

## Production Deployment

### System Requirements

- **CPU**: 4+ cores recommended
- **RAM**: 8GB minimum, 16GB+ recommended
- **Storage**: 50GB+ free space for video processing
- **GPU**: NVIDIA GPU with 4GB+ VRAM (optional, for AI acceleration)
- **Network**: Stable internet connection for model downloads

### Production Setup

1. **Server Preparation**

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install system dependencies
sudo apt install -y python3.8 python3-pip ffmpeg nginx

# Install Docker (optional)
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
```

2. **Application Deployment**

```bash
# Create application user
sudo useradd -m -s /bin/bash vr180
sudo su - vr180

# Clone and setup application
git clone <repository-url> /home/vr180/vr180-platform
cd /home/vr180/vr180-platform

# Setup production environment
cp .env.example .env
# Edit .env with production settings

# Install dependencies
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

3. **Systemd Service**

Create `/etc/systemd/system/vr180-platform.service`:

```ini
[Unit]
Description=VR180 Video Conversion Platform
After=network.target

[Service]
Type=simple
User=vr180
Group=vr180
WorkingDirectory=/home/vr180/vr180-platform
Environment=PATH=/home/vr180/vr180-platform/venv/bin
ExecStart=/home/vr180/vr180-platform/venv/bin/python run.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start service
sudo systemctl enable vr180-platform
sudo systemctl start vr180-platform
sudo systemctl status vr180-platform
```

4. **Nginx Configuration**

```bash
# Copy nginx configuration
sudo cp nginx.conf /etc/nginx/sites-available/vr180-platform
sudo ln -s /etc/nginx/sites-available/vr180-platform /etc/nginx/sites-enabled/

# Test and reload nginx
sudo nginx -t
sudo systemctl reload nginx
```

## Cloud Deployment

### AWS EC2

1. **Launch EC2 Instance**
   - AMI: Ubuntu 20.04 LTS
   - Instance Type: t3.large or larger
   - Storage: 50GB+ EBS volume
   - Security Group: Allow HTTP (80), HTTPS (443), SSH (22)

2. **Setup Application**

```bash
# Connect to instance
ssh -i your-key.pem ubuntu@your-instance-ip

# Follow production setup steps above
```

3. **Configure Domain and SSL**

```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx

# Get SSL certificate
sudo certbot --nginx -d your-domain.com
```

### Google Cloud Platform

1. **Create Compute Engine Instance**
   - Machine Type: e2-standard-4 or larger
   - Boot Disk: Ubuntu 20.04 LTS, 50GB+
   - Firewall: Allow HTTP and HTTPS traffic

2. **Deploy with Docker**

```bash
# Install Docker
sudo apt update
sudo apt install -y docker.io docker-compose

# Clone and deploy
git clone <repository-url>
cd vr180-platform
docker-compose up -d
```

### Azure Container Instances

```bash
# Create resource group
az group create --name vr180-rg --location eastus

# Deploy container
az container create \
  --resource-group vr180-rg \
  --name vr180-platform \
  --image your-registry/vr180-platform:latest \
  --ports 5000 \
  --environment-variables FAST_MODE=false \
  --memory 4 \
  --cpu 2
```

## Environment Configuration

### Key Environment Variables

```bash
# Application Settings
HOST=0.0.0.0
PORT=5000
DEBUG=false
WORKERS=4

# Processing Settings
FAST_MODE=false          # Set to false for AI mode
MAX_FILE_SIZE=500        # MB
MAX_CONCURRENT_JOBS=3

# AI Model Settings
CUDA_VISIBLE_DEVICES=0   # GPU device ID
MODEL_CACHE_DIR=./models
BATCH_SIZE=4

# Security
SECRET_KEY=your-secret-key
ALLOWED_ORIGINS=*

# Logging
LOG_LEVEL=INFO
LOG_FILE=vr180_platform.log
```

### Performance Tuning

```bash
# For high-performance deployment
WORKERS=8                # Number of worker processes
MAX_CONCURRENT_JOBS=6    # Concurrent video processing jobs
BATCH_SIZE=8             # AI model batch size
FFMPEG_THREADS=4         # FFmpeg encoding threads

# For memory-constrained environments
WORKERS=2
MAX_CONCURRENT_JOBS=1
BATCH_SIZE=1
FFMPEG_THREADS=2
```

## Troubleshooting

### Common Issues

1. **FFmpeg Not Found**
```bash
# Install FFmpeg
sudo apt install ffmpeg  # Ubuntu/Debian
brew install ffmpeg      # macOS
# Windows: Download from https://ffmpeg.org/
```

2. **CUDA/GPU Issues**
```bash
# Check GPU availability
nvidia-smi

# Install CUDA toolkit
# Follow NVIDIA's installation guide

# Verify PyTorch CUDA support
python -c "import torch; print(torch.cuda.is_available())"
```

3. **Memory Issues**
```bash
# Reduce batch size
echo "BATCH_SIZE=1" >> .env

# Limit concurrent jobs
echo "MAX_CONCURRENT_JOBS=1" >> .env

# Monitor memory usage
htop
```

4. **Port Already in Use**
```bash
# Find process using port 5000
sudo lsof -i :5000

# Kill process or change port
echo "PORT=8000" >> .env
```

### Logs and Monitoring

```bash
# View application logs
tail -f logs/vr180_platform.log

# Docker logs
docker-compose logs -f

# System service logs
sudo journalctl -u vr180-platform -f

# Monitor system resources
htop
iostat -x 1
```

### Performance Monitoring

```bash
# Check API health
curl http://localhost:5000/health

# Monitor processing jobs
curl http://localhost:5000/api/jobs

# Check system metrics
curl http://localhost:5000/api/system/stats
```

## Security Considerations

1. **File Upload Security**
   - Validate file types and sizes
   - Scan uploaded files for malware
   - Use secure file storage

2. **Network Security**
   - Use HTTPS in production
   - Configure firewall rules
   - Implement rate limiting

3. **Access Control**
   - Implement authentication if needed
   - Use API keys for programmatic access
   - Monitor access logs

## Backup and Recovery

```bash
# Backup processed videos
tar -czf backup-$(date +%Y%m%d).tar.gz processed/

# Backup configuration
cp .env .env.backup

# Database backup (if using database)
# pg_dump or mysqldump commands
```

## Support

For deployment issues:

1. Check the logs first
2. Verify environment configuration
3. Test with minimal settings
4. Check system resources
5. Review this deployment guide

---

**Note**: This platform is designed for demonstration and assessment purposes. For production use, consider additional security measures, monitoring, and scaling strategies based on your specific requirements.
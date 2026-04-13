# Deployment Guide

## Table of Contents

- [Prerequisites](#prerequisites)
- [Local Development](#local-development)
- [Docker Deployment](#docker-deployment)
- [Production Deployment](#production-deployment)
- [Environment Configuration](#environment-configuration)
- [Health Checks & Monitoring](#health-checks--monitoring)

## Prerequisites

### Required Software

1. **Ollama** - LLM inference engine
   - Download: https://ollama.ai
   - Install and pull model:
     ```bash
     ollama pull qwen3-coder:30b
     ollama serve
     ```

2. **Python 3.11+**
   ```bash
   python --version  # Should be 3.11 or higher
   ```

3. **Node.js 18+**
   ```bash
   node --version  # Should be v18 or higher
   ```

4. **Docker & Docker Compose** (for containerized deployment)
   ```bash
   docker --version
   docker-compose --version
   ```

## Local Development

### Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.sample .env

# Edit .env file with your configuration
# OLLAMA_URL=http://localhost:11434
# OLLAMA_MODEL=qwen3-coder:30b

# Run the backend
python main.py
```

Backend should be running at `http://localhost:8000`

### Frontend Setup

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Copy environment template
cp .env.sample .env

# Edit .env file
# VITE_API_URL=http://localhost:8000

# Run development server
npm run dev
```

Frontend should be running at `http://localhost:5173`

### Verify Installation

1. Check backend health:
   ```bash
   curl http://localhost:8000/health
   ```

2. Check frontend:
   - Open `http://localhost:5173` in your browser
   - Try running a simple analysis

## Docker Deployment

### Quick Start with Docker Compose

```bash
# From project root directory
docker-compose up -d
```

This will start:
- Backend API on port 8000
- Frontend on port 80

### Manual Docker Build

#### Backend

```bash
cd backend
docker build -t stats-pipeline-backend .
docker run -p 8000:8000 \
  -e OLLAMA_URL=http://host.docker.internal:11434 \
  stats-pipeline-backend
```

#### Frontend

```bash
cd frontend
docker build -t stats-pipeline-frontend .
docker run -p 80:80 stats-pipeline-frontend
```

## Production Deployment

### 1. Environment Configuration

Create production `.env` files:

**backend/.env.production**:
```env
OLLAMA_URL=http://ollama-service:11434
OLLAMA_MODEL=qwen3-coder:30b
LOG_LEVEL=WARNING
ALLOWED_ORIGINS=https://yourdomain.com
ENABLE_RATE_LIMITING=true
RATE_LIMIT_PER_MINUTE=30
```

**frontend/.env.production**:
```env
VITE_API_URL=https://api.yourdomain.com
```

### 2. Build Production Images

```bash
# Backend
docker build -t your-registry/stats-pipeline-backend:latest -f backend/Dockerfile backend/

# Frontend with production env
docker build \
  --build-arg VITE_API_URL=https://api.yourdomain.com \
  -t your-registry/stats-pipeline-frontend:latest \
  -f frontend/Dockerfile frontend/
```

### 3. Deploy with Docker Compose

Update `docker-compose.yml` for production:

```yaml
version: '3.8'

services:
  backend:
    image: your-registry/stats-pipeline-backend:latest
    restart: always
    environment:
      - OLLAMA_URL=${OLLAMA_URL}
      - LOG_LEVEL=WARNING
    volumes:
      - /var/log/stats-pipeline:/app/logs
      - /var/cache/stats-pipeline:/app/.cache
    deploy:
      replicas: 2
      resources:
        limits:
          cpus: '2'
          memory: 4G

  frontend:
    image: your-registry/stats-pipeline-frontend:latest
    restart: always
    ports:
      - "443:443"
      - "80:80"
    volumes:
      - ./ssl:/etc/nginx/ssl
```

### 4. HTTPS Configuration

Add SSL certificate to nginx.conf:

```nginx
server {
    listen 443 ssl http2;
    server_name yourdomain.com;
    
    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    
    # ... rest of configuration
}
```

### 5. Database & Persistence (Optional)

For production, consider:
- External caching (Redis)
- Persistent storage for logs
- Backup strategy for cache

## Health Checks & Monitoring

### Built-in Health Endpoints

**Backend Health Check**:
```bash
curl http://localhost:8000/health
```

Response:
```json
{
  "status": "healthy",
  "services": {
    "ollama": "connected",
    "cache": "operational",
    "api": "operational"
  }
}
```

### Monitoring with Docker Healthchecks

Docker Compose includes healthchecks:

```bash
# Check container health
docker ps

# View health check logs
docker inspect <container-id> | jq '.[].State.Health'
```

### Log Management

Logs are stored in:
- Development: `backend/logs/`
- Production (Docker): `/var/log/stats-pipeline/`

View logs:
```bash
# Docker logs
docker-compose logs -f backend

# File logs
tail -f backend/logs/api.json
```

### Metrics & Observability

Consider integrating:
- **Prometheus** - Metrics collection
- **Grafana** - Visualization dashboards
- **Sentry** - Error tracking

## Troubleshooting

### Backend won't start

1. Check Ollama is running:
   ```bash
   curl http://localhost:11434/api/tags
   ```

2. Check port 8000 availability:
   ```bash
   netstat -an | grep 8000
   ```

3. Check logs:
   ```bash
   cat backend/logs/api.json
   ```

### Frontend can't connect to backend

1. Verify CORS settings in backend
2. Check frontend environment variable:
   ```bash
   cat frontend/.env
   ```
3. Check network connectivity

### Docker deployment issues

1. Check Docker daemon:
   ```bash
   docker info
   ```

2. Check container logs:
   ```bash
   docker-compose logs
   ```

3. Restart services:
   ```bash
   docker-compose restart
   ```

See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for more details.

## Scaling Considerations

### Horizontal Scaling

- Use load balancer (nginx, HAProxy)
- Deploy multiple backend containers
- Share cache layer (Redis)
- Use external Ollama service

### Performance Optimization

1. **Caching**:
   - Enable aggressive caching for frequent queries
   - Use CDN for frontend static assets

2. **Ollama**:
   - Use dedicated Ollama server with GPU
   - Consider model quantization for speed

3. **Database**:
   - Use external Redis for caching
   - Implement cache warming strategies

## Security Checklist

- [ ] Update CORS allowed origins (no `*` in production)
- [ ] Enable HTTPS/TLS
- [ ] Set up rate limiting
- [ ] Configure firewall rules
- [ ] Regular security updates
- [ ] Secure API keys and secrets
- [ ] Enable audit logging
- [ ] Set up intrusion detection

## Backup & Recovery

### Cache Backup

```bash
# Backup cache directory
tar -czf cache-backup-$(date +%Y%m%d).tar.gz backend/.cache/

# Restore from backup
tar -xzf cache-backup-20240101.tar.gz -C backend/
```

### Log Rotation

Configure logrotate:

```bash
/var/log/stats-pipeline/*.json {
    daily
    rotate 30
    compress
    delaycompress
    missingok
}
```

## Support

For deployment issues:
- Check [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- Review [GitHub Issues](issues/)
- Join [Discord Community](https://discord.gg/readytensor)

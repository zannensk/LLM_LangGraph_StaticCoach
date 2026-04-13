# Troubleshooting Guide

## Quick Diagnosis

### Backend Issues

#### Problem: Backend won't start

**Symptoms**: `python main.py` fails or exits immediately

**Solutions**:

1. Check Python version:
   ```bash
   python --version  # Must be 3.11+
   ```

2. Verify dependencies are installed:
   ```bash
   pip list | grep fastapi
   ```

3. Check if port 8000 is available:
   ```bash
   # Windows
   netstat -ano | findstr :8000
   
   # Linux/Mac
   lsof -i :8000
   ```

4. View error logs:
   ```bash
   cat backend/logs/api.json | tail -n 50
   ```

#### Problem: "Ollama connection failed"

**Symptoms**: 500 errors, health check shows `ollama: disconnected`

**Solutions**:

1. Verify Ollama is running:
   ```bash
   curl http://localhost:11434/api/tags
   ```

2. Check Ollama service:
   ```bash
   # Start Ollama
   ollama serve
   ```

3. Verify model is downloaded:
   ```bash
   ollama list
   # If model missing:
   ollama pull qwen3-coder:30b
   ```

4. Check firewall settings (Ollama uses port 11434)

#### Problem: Input validation errors

**Symptoms**: 400 errors with "malicious content" message

**Solutions**:

This is working as intended - the input contains potentially dangerous content:
- Remove `<script>` tags
- Remove SQL commands (`DROP`, `DELETE`, etc.)
- Remove path traversal attempts (`../`)

Example valid input:
```
VR教学是否提升学习成绩？
```

### Frontend Issues

#### Problem: Frontend can't connect to backend

**Symptoms**: Network errors, CORS errors in console

**Solutions**:

1. Check backend is running:
   ```bash
   curl http://localhost:8000/health
   ```

2. Verify frontend environment:
   ```bash
   cat frontend/.env
   # Should contain: VITE_API_URL=http://localhost:8000
   ```

3. Check CORS configuration in `backend/main.py`:
   ```python
   allow_origins=["*"]  # Should allow your frontend origin
   ```

4. Clear browser cache and reload

#### Problem: PWA won't install

**Symptoms**: No install prompt appears

**Solutions**:

1. PWA requires HTTPS in production (localhost is exempt)
   
2. Check browser console for manifest/service worker errors

3. Verify manifest.json is accessible:
   ```bash
   curl http://localhost:5173/manifest.json
   ```

4. Force service worker registration:
   - Open Dev Tools > Application > Service Workers
   - Click "Update" or "Unregister" and reload

5. Ensure all PWA requirements are met:
   - Valid manifest
   - Service worker registered
   - HTTPS (except localhost)
   - Start URL responds with  200

#### Problem: Offline mode not working

**Symptoms**: App doesn't work offline, no cached data

**Solutions**:

1. Verify service worker is active:
   - Open Dev Tools > Application > Service Workers
   - Should show "activated and running"

2. Check cache storage:
   - Dev Tools > Application > Cache Storage
   - Should see cached API responses

3. Try online first, then go offline:
   - Run a pipeline while online
   - Disconnect from internet
   - Try viewing the same results

### Docker Issues

#### Problem: Docker build fails

**Symptoms**: `docker build` errors

**Solutions**:

1. Check Docker daemon is running:
   ```bash
   docker info
   ```

2. Increase Docker memory:
   - Docker Desktop > Settings > Resources
   - Set memory to at least 4GB

3. Clear Docker cache:
   ```bash
   docker system prune -a
   ```

4. Build with no cache:
   ```bash
   docker build --no-cache -t stats-pipeline-backend backend/
   ```

#### Problem: Docker containers won't start

**Symptoms**: `docker-compose up` fails or containers exit

**Solutions**:

1. Check logs:
   ```bash
   docker-compose logs backend
   docker-compose logs frontend
   ```

2. Check port conflicts:
   ```bash
   docker ps
   netstat -an | grep 8000
   ```

3. Verify environment variables:
   ```bash
   docker-compose config
   ```

4. Restart with fresh containers:
   ```bash
   docker-compose down -v
   docker-compose up -d
   ```

#### Problem: "Ollama not accessible" in Docker

**Symptoms**: Backend can't connect to Ollama from container

**Solutions**:

1. Use `host.docker.internal` instead of `localhost`:
   ```yaml
   environment:
     - OLLAMA_URL=http://host.docker.internal:11434
   ```

2. On Linux, use host network mode:
   ```yaml
   network_mode: "host"
   ```

3. Or run Ollama in Docker (advanced):
   ```yaml
   services:
     ollama:
       image: ollama/ollama
       ports:
         - "11434:11434"
   ```

### Testing Issues

#### Problem: Tests fail

**Symptoms**: `pytest` shows failures

**Solutions**:

1. Install test dependencies:
   ```bash
   pip install pytest pytest-asyncio pytest-cov pytest-mock
   ```

2. Check Ollama is running (for integration tests):
   ```bash
   ollama serve
   ```

3. Run only unit tests (no Ollama required):
   ```bash
   pytest -m unit
   ```

4. Skip slow tests:
   ```bash
   pytest -m "not slow"
   ```

5. View test logs:
   ```bash
   pytest -v -s
   ```

#### Problem: Coverage below 70%

**Symptoms**: Coverage report shows < 70%

**Solutions**:

1. Run coverage report:
   ```bash
   pytest --cov=agents --cov=middleware --cov=utils --cov-report=html
   ```

2. Open coverage report:
   ```bash
   open htmlcov/index.html
   ```

3. Add tests for uncovered lines (shown in red)

### Performance Issues

#### Problem: Pipeline is slow

**Symptoms**: > 30 seconds for simple queries

**Solutions**:

1. Check if caching is working:
   - Same query should be instant on second run
   - Look for `"cached": true` in response

2. Verify Ollama model performance:
   ```bash
   time ollama run qwen3-coder:30b "Hello"
   ```

3. Consider using a smaller/faster model:
   ```env
   OLLAMA_MODEL=qwen2.5  # Smaller model
   ```

4. Check system resources:
   - CPU/memory usage
   - Disk I/O
   - Network latency to Ollama

5. Enable aggressive caching:
   ```env
   CACHE_MAX_AGE_HOURS=168  # 1 week
   ```

### Security Issues

#### Problem: "Sensitive content detected"

**Symptoms**: Output filter blocks legitimate content

**Solutions**:

1. This is a safety feature preventing data leakage
   
2. Check what was detected:
   - Email addresses
   - Phone numbers
   - API keys/passwords

3. If false positive, the content will be redacted with `[REDACTED_TYPE]`

4. To disable in development only:
   ```python
   # In middleware/output_filter.py (NOT recommended for production)
   OutputFilter.filter_output(data, strict_mode=False)
   ```

## Common Error Messages

### `InputValidationError: Input cannot be empty`
- **Cause**: Empty or whitespace-only input
- **Fix**: Provide actual text in the input field

### `AgentTimeoutError: Operation timed out`
- **Cause**: LLM taking too long to respond
- **Fix**: Check Ollama performance, consider faster model

### `OllamaConnectionError: Circuit breaker is OPEN`
- **Cause**: Too many failed Ollama requests
- **Fix**: Restart Ollama service, check network, wait for circuit breaker reset (60s)

### `HTTPException: 500 Internal Server Error`
- **Cause**: Unexpected error in backend
- **Fix**: Check logs in `backend/logs/api.json`

## Getting Help

Still stuck? Try these resources:

1. **Check logs**:
   ```bash
   # Backend logs
   tail -f backend/logs/api.json
   
   # Docker logs
   docker-compose logs -f
   ```

2. **Enable debug logging**:
   ```env
   LOG_LEVEL=DEBUG
   ```

3. **Search existing issues**:
   - GitHub Issues
   - Discord community

4. **Create a new issue**:
   - Include error logs
   - System information (OS, Python version, etc.)
   - Steps to reproduce

5. **Join Discord community**:
   - https://discord.gg/readytensor
   - Ask in #support channel

## Preventive Measures

### Regular Maintenance

1. **Update dependencies**:
   ```bash
   pip list --outdated
   npm outdated
   ```

2. **Clear cache periodically**:
   ```bash
   rm -rf backend/.cache/*
   ```

3. **Monitor logs for errors**:
   ```bash
   grep -i error backend/logs/api.json
   ```

4. **Run health checks**:
   ```bash
   curl http://localhost:8000/health
   ```

### Best Practices

- ✅ Keep Ollama updated
- ✅ Use environment variables for configuration
- ✅ Don't commit `.env` files
- ✅ Monitor system resources
- ✅ Back up cache for frequently used queries
- ✅ Test after updates

##Performance Tuning

### Backend Optimization

1. **Increase cache duration**:
   ```env
   CACHE_MAX_AGE_HOURS=168
   ```

2. **Use faster LLM model**:
   ```env
   OLLAMA_MODEL=qwen2.5  # vs qwen3-coder:30b
   ```

3. **Adjust timeouts**:
   ```python
   # In utils/resilience.py
   @timeout_handler(timeout_seconds=60.0)  # Increase if needed
   ```

### Frontend Optimization

1. **Enable service worker** (automatic in production)

2. **Use production build**:
   ```bash
   npm run build
   npm run preview
   ```

3. **Enable caching headers** (configured in nginx.conf)

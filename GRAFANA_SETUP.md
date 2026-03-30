# Grafana Setup for vLLM Monitoring

This guide explains how to set up Grafana to monitor your vLLM deployment on RunPod.

## Overview

vLLM exposes Prometheus metrics that can be scraped and visualized in Grafana. This setup allows you to monitor:

- Request latency
- Throughput (tokens/second)
- GPU utilization
- Memory usage
- Queue depth
- Model loading status

## Architecture

```
vLLM Server → Prometheus → Grafana
   :8000        :9090       :3000
```

## Step 1: Enable Metrics in vLLM

Start vLLM with metrics enabled:

```bash
python -m vllm.entrypoints.openai.api_server \
    --model meta-llama/Llama-2-7b-chat-hf \
    --host 0.0.0.0 \
    --port 8000 \
    --disable-log-requests
```

vLLM exposes metrics at `http://localhost:8000/metrics`

## Step 2: Set Up Prometheus

### Option A: Docker (Recommended)

Create `prometheus.yml`:

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 'vllm'
    static_configs:
      - targets: ['host.docker.internal:8000']  # or your vLLM server address
    metrics_path: /metrics
```

Run Prometheus:

```bash
docker run -d \
    --name prometheus \
    -p 9090:9090 \
    -v $(pwd)/prometheus.yml:/etc/prometheus/prometheus.yml \
    prom/prometheus
```

### Option B: Install Directly

```bash
# Download Prometheus
wget https://github.com/prometheus/prometheus/releases/download/v2.47.0/prometheus-2.47.0.linux-amd64.tar.gz
tar xvfz prometheus-*.tar.gz
cd prometheus-*

# Create config and run
./prometheus --config.file=prometheus.yml
```

## Step 3: Set Up Grafana

### Option A: Docker (Recommended)

```bash
docker run -d \
    --name grafana \
    -p 3000:3000 \
    grafana/grafana
```

### Option B: Grafana Cloud

1. Go to [grafana.com](https://grafana.com)
2. Create a free account
3. Create a new stack
4. Note your Grafana URL

## Step 4: Connect Grafana to Prometheus

1. Open Grafana at `http://localhost:3000` (default login: admin/admin)
2. Go to **Configuration** → **Data Sources**
3. Click **Add data source**
4. Select **Prometheus**
5. Set URL: `http://localhost:9090` (or your Prometheus address)
6. Click **Save & Test**

## Step 5: Import vLLM Dashboard

### Create Custom Dashboard

1. Go to **Dashboards** → **New Dashboard**
2. Add panels for key metrics

### Key vLLM Metrics to Monitor

| Metric | Description | Panel Type |
|--------|-------------|------------|
| `vllm:num_requests_running` | Active requests | Gauge |
| `vllm:num_requests_waiting` | Queued requests | Gauge |
| `vllm:gpu_cache_usage_perc` | GPU KV cache usage | Gauge |
| `vllm:num_preemptions_total` | Total preemptions | Counter |
| `vllm:prompt_tokens_total` | Total prompt tokens | Counter |
| `vllm:generation_tokens_total` | Total generated tokens | Counter |
| `vllm:request_latency_seconds` | Request latency | Histogram |
| `vllm:time_to_first_token_seconds` | TTFT latency | Histogram |

### Sample Grafana Panel Queries

**Requests per Second:**
```promql
rate(vllm:num_requests_running[5m])
```

**Tokens per Second:**
```promql
rate(vllm:generation_tokens_total[5m])
```

**Average Latency:**
```promql
histogram_quantile(0.95, rate(vllm:request_latency_seconds_bucket[5m]))
```

**GPU Cache Usage:**
```promql
vllm:gpu_cache_usage_perc
```

## Step 6: Set Up Alerts (Optional)

### Example Alert Rules

Create alerts in Grafana for:

1. **High Latency Alert**
```yaml
alert: HighLatency
expr: histogram_quantile(0.95, rate(vllm:request_latency_seconds_bucket[5m])) > 10
for: 5m
labels:
  severity: warning
annotations:
  summary: "High latency detected"
```

2. **Queue Depth Alert**
```yaml
alert: HighQueueDepth
expr: vllm:num_requests_waiting > 100
for: 2m
labels:
  severity: warning
annotations:
  summary: "Request queue is building up"
```

3. **GPU Memory Alert**
```yaml
alert: HighGPUCacheUsage
expr: vllm:gpu_cache_usage_perc > 95
for: 5m
labels:
  severity: critical
annotations:
  summary: "GPU cache nearly full"
```

## RunPod-Specific Configuration

### Accessing Metrics from Outside RunPod

1. **Use RunPod Proxy**: Your metrics endpoint will be available at:
   ```
   https://{POD_ID}-8000.proxy.runpod.net/metrics
   ```

2. **Configure Prometheus** to scrape the external URL:
   ```yaml
   scrape_configs:
     - job_name: 'vllm-runpod'
       scheme: https
       static_configs:
         - targets: ['xxx-8000.proxy.runpod.net']
       metrics_path: /metrics
   ```

### Running Prometheus & Grafana on RunPod

If running everything on RunPod:

```bash
# Install Docker (if not available)
curl -fsSL https://get.docker.com | sh

# Create docker-compose.yml
cat << 'EOF' > docker-compose.yml
version: '3'
services:
  prometheus:
    image: prom/prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
    network_mode: host

  grafana:
    image: grafana/grafana
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    network_mode: host
EOF

# Start services
docker-compose up -d
```

## Troubleshooting

### Metrics Not Showing

1. Verify vLLM metrics endpoint: `curl http://localhost:8000/metrics`
2. Check Prometheus targets: `http://localhost:9090/targets`
3. Verify network connectivity between services

### Connection Issues

- Ensure ports are exposed correctly
- Check firewall rules
- Verify RunPod proxy URLs are correct

### No Data in Grafana

1. Check Prometheus data source is connected
2. Verify time range selection
3. Check if metrics are being scraped (Prometheus UI → Status → Targets)

## Quick Reference

| Service | Default Port | URL |
|---------|--------------|-----|
| vLLM API | 8000 | `http://localhost:8000` |
| vLLM Metrics | 8000 | `http://localhost:8000/metrics` |
| Prometheus | 9090 | `http://localhost:9090` |
| Grafana | 3000 | `http://localhost:3000` |

## Resources

- [vLLM Documentation](https://docs.vllm.ai/)
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [RunPod Documentation](https://docs.runpod.io/)

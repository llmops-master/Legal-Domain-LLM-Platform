#!/bin/bash

# Pilot Monitoring Script
# Monitors system performance during pilot testing

set -e

# Configuration
SERVING_URL="http://localhost:8000"
PROMETHEUS_URL="http://localhost:9090"
GRAFANA_URL="http://localhost:3001"
RESULTS_DIR="./pilot/results"
MONITORING_DIR="./pilot/monitoring"

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

# Initialize monitoring
init_monitoring() {
    mkdir -p "$MONITORING_DIR"
    mkdir -p "$RESULTS_DIR"

    print_info "Initializing pilot monitoring..."
}

# Check system health
check_system_health() {
    print_info "Checking system health..."

    local health_status=""

    # Check serving API
    if curl -s "$SERVING_URL/health" > /dev/null; then
        health_status="${health_status}serving:healthy "
    else
        health_status="${health_status}serving:unhealthy "
    fi

    # Check Prometheus
    if curl -s "$PROMETHEUS_URL/-/healthy" > /dev/null; then
        health_status="${health_status}prometheus:healthy "
    else
        health_status="${health_status}prometheus:unhealthy "
    fi

    # Check Grafana
    if curl -s "$GRAFANA_URL/api/health" > /dev/null; then
        health_status="${health_status}grafana:healthy "
    else
        health_status="${health_status}grafana:unhealthy "
    fi

    echo "$health_status"
}

# Collect performance metrics
collect_metrics() {
    print_info "Collecting performance metrics..."

    local timestamp=$(date +%s)
    local metrics_file="$MONITORING_DIR/metrics_$timestamp.json"

    # Collect serving metrics
    local serving_metrics=$(curl -s "$SERVING_URL/metrics" 2>/dev/null || echo "{}")

    # Collect system metrics
    local system_metrics=$(python3 -c "
import psutil
import json

# CPU and memory usage
cpu_percent = psutil.cpu_percent(interval=1)
memory = psutil.virtual_memory()
disk = psutil.disk_usage('/')

metrics = {
    'cpu_percent': cpu_percent,
    'memory_percent': memory.percent,
    'memory_used_gb': round(memory.used / (1024**3), 2),
    'memory_total_gb': round(memory.total / (1024**3), 2),
    'disk_percent': disk.percent,
    'disk_used_gb': round(disk.used / (1024**3), 2),
    'disk_total_gb': round(disk.total / (1024**3), 2)
}

print(json.dumps(metrics))
" 2>/dev/null || echo "{}")

    # Collect Prometheus metrics (if available)
    local prom_metrics=""
    if curl -s "$PROMETHEUS_URL/-/healthy" > /dev/null; then
        # Query key metrics
        local query_response_time='avg(rate(http_request_duration_seconds_sum{job=\"serving\"}[5m])) / avg(rate(http_request_duration_seconds_count{job=\"serving\"}[5m]))'
        local query_error_rate='rate(http_requests_total{job=\"serving\",status=~\"5..\"}[5m]) / rate(http_requests_total{job=\"serving\"}[5m]) * 100'

        local avg_response_time=$(curl -s -G "$PROMETHEUS_URL/api/v1/query" --data-urlencode "query=$query_response_time" | jq -r '.data.result[0].value[1]' 2>/dev/null || echo "null")
        local error_rate=$(curl -s -G "$PROMETHEUS_URL/api/v1/query" --data-urlencode "query=$query_error_rate" | jq -r '.data.result[0].value[1]' 2>/dev/null || echo "null")

        prom_metrics=$(cat << EOF
{
  "avg_response_time": $avg_response_time,
  "error_rate_percent": $error_rate
}
EOF
)
    else
        prom_metrics="{}"
    fi

    # Combine all metrics
    cat > "$metrics_file" << EOF
{
  "timestamp": $timestamp,
  "datetime": "$(date -Iseconds)",
  "serving_metrics": $serving_metrics,
  "system_metrics": $system_metrics,
  "prometheus_metrics": $prom_metrics
}
EOF

    print_status "Metrics collected: $(basename "$metrics_file")"
    echo "$metrics_file"
}

# Analyze metrics for issues
analyze_metrics() {
    local metrics_file="$1"

    print_info "Analyzing metrics for issues..."

    local issues_found=false

    # Check CPU usage
    local cpu_percent=$(jq -r '.system_metrics.cpu_percent' "$metrics_file" 2>/dev/null || echo "0")
    if (( $(echo "$cpu_percent > 80" | bc -l) )); then
        print_warning "High CPU usage: ${cpu_percent}%"
        issues_found=true
    fi

    # Check memory usage
    local memory_percent=$(jq -r '.system_metrics.memory_percent' "$metrics_file" 2>/dev/null || echo "0")
    if (( $(echo "$memory_percent > 85" | bc -l) )); then
        print_warning "High memory usage: ${memory_percent}%"
        issues_found=true
    fi

    # Check response time
    local avg_response_time=$(jq -r '.prometheus_metrics.avg_response_time' "$metrics_file" 2>/dev/null || echo "null")
    if [ "$avg_response_time" != "null" ] && (( $(echo "$avg_response_time > 5.0" | bc -l) )); then
        print_warning "Slow response time: ${avg_response_time}s"
        issues_found=true
    fi

    # Check error rate
    local error_rate=$(jq -r '.prometheus_metrics.error_rate_percent' "$metrics_file" 2>/dev/null || echo "null")
    if [ "$error_rate" != "null" ] && (( $(echo "$error_rate > 5.0" | bc -l) )); then
        print_warning "High error rate: ${error_rate}%"
        issues_found=true
    fi

    if [ "$issues_found" = false ]; then
        print_status "All metrics within acceptable ranges"
    fi

    return $([ "$issues_found" = true ] && echo 1 || echo 0)
}

# Generate monitoring report
generate_monitoring_report() {
    local metrics_files=("$MONITORING_DIR"/metrics_*.json)
    local report_file="$RESULTS_DIR/monitoring_report_$(date +%Y%m%d_%H%M%S).md"

    print_info "Generating monitoring report..."

    # Get latest metrics
    local latest_metrics=""
    if [ ${#metrics_files[@]} -gt 0 ]; then
        latest_metrics=$(ls -t "$MONITORING_DIR"/metrics_*.json | head -1)
    fi

    cat > "$report_file" << EOF
# Pilot Testing - System Monitoring Report

**Date:** $(date)
**Monitoring Period:** Last collection cycle

## System Health Status
$(check_system_health | sed 's/ /\\n- /g; s/^/- /')

## Current Metrics

### System Resources
$(if [ -n "$latest_metrics" ]; then
    jq -r '.system_metrics | "- CPU Usage: \(.cpu_percent)%\n- Memory Usage: \(.memory_percent)% (\(.memory_used_gb)GB / \(.memory_total_gb)GB)\n- Disk Usage: \(.disk_percent)% (\(.disk_used_gb)GB / \(.disk_total_gb)GB)"' "$latest_metrics" 2>/dev/null || echo "- Metrics parsing failed"
else
    echo "- No metrics collected yet"
fi)

### Application Performance
$(if [ -n "$latest_metrics" ]; then
    jq -r '.prometheus_metrics | "- Average Response Time: \(.avg_response_time // "N/A")s\n- Error Rate: \(.error_rate_percent // "N/A")%"' "$latest_metrics" 2>/dev/null || echo "- Prometheus metrics not available"
else
    echo "- No metrics collected yet"
fi)

## Issues Detected
$(analyze_metrics "$latest_metrics" 2>&1 | grep -E "(High|Slow)" | sed 's/^/- /' || echo "- No issues detected")

## Recommendations

### Performance Optimization
1. **CPU Usage:** $([ $(jq -r '.system_metrics.cpu_percent // 0' "$latest_metrics" 2>/dev/null) -gt 80 ] && echo "Consider scaling up CPU resources or optimizing compute-intensive operations" || echo "CPU usage is acceptable")
2. **Memory Usage:** $([ $(jq -r '.system_metrics.memory_percent // 0' "$latest_metrics" 2>/dev/null) -gt 85 ] && echo "Monitor memory leaks and consider increasing memory allocation" || echo "Memory usage is acceptable")
3. **Response Time:** $([ "$(jq -r '.prometheus_metrics.avg_response_time // "null"' "$latest_metrics" 2>/dev/null)" != "null" ] && [ $(jq -r '.prometheus_metrics.avg_response_time // 0' "$latest_metrics" 2>/dev/null | awk '{if($1>5.0) print 1; else print 0}') -eq 1 ] && echo "Optimize query processing or consider model optimization" || echo "Response times are acceptable")

### Monitoring Setup
1. **Grafana Dashboards:** Access at $GRAFANA_URL for detailed visualizations
2. **Prometheus Metrics:** Query at $PROMETHEUS_URL for raw metrics
3. **Alert Manager:** Check for active alerts and notification rules

### Next Steps
1. Continue monitoring during peak usage periods
2. Set up automated alerts for critical thresholds
3. Collect performance baselines for comparison
4. Plan capacity scaling based on usage patterns

## Monitoring Configuration

### Metrics Collection
- **Frequency:** Every 5 minutes during pilot testing
- **Retention:** 7 days of metrics data
- **Storage:** Local JSON files in $MONITORING_DIR

### Alert Thresholds
- **CPU Usage:** > 80% sustained
- **Memory Usage:** > 85% sustained
- **Response Time:** > 5 seconds average
- **Error Rate:** > 5% of requests

### Dashboards Available
- **System Overview:** CPU, memory, disk usage
- **Application Metrics:** Request rates, response times, error rates
- **Model Performance:** Inference times, accuracy metrics
- **User Experience:** Query success rates, feedback scores

---
*Report generated by automated monitoring system*
EOF

    print_status "Monitoring report generated: $report_file"
}

# Continuous monitoring loop
continuous_monitoring() {
    local duration_minutes="${1:-60}"  # Default 1 hour
    local interval_seconds=300  # 5 minutes

    print_info "Starting continuous monitoring for $duration_minutes minutes..."

    local end_time=$(( $(date +%s) + (duration_minutes * 60) ))
    local iteration=1

    while [ $(date +%s) -lt $end_time ]; do
        echo ""
        print_info "Monitoring iteration $iteration - $(date)"

        local metrics_file=$(collect_metrics)
        analyze_metrics "$metrics_file"

        iteration=$((iteration + 1))

        # Wait for next interval (unless this is the last iteration)
        if [ $(date +%s) -lt $((end_time - interval_seconds)) ]; then
            print_info "Waiting $interval_seconds seconds until next collection..."
            sleep $interval_seconds
        fi
    done

    print_status "Continuous monitoring completed"
}

# Main execution
main() {
    local mode="${1:-single}"
    local duration="${2:-60}"

    echo -e "${BLUE}=================================${NC}"
    echo -e "${BLUE}  Legal LLM Platform - Monitoring${NC}"
    echo -e "${BLUE}=================================${NC}"
    echo ""

    init_monitoring

    case $mode in
        "single")
            local metrics_file=$(collect_metrics)
            analyze_metrics "$metrics_file"
            generate_monitoring_report
            ;;
        "continuous")
            continuous_monitoring "$duration"
            generate_monitoring_report
            ;;
        *)
            print_error "Invalid mode. Use 'single' or 'continuous'"
            exit 1
            ;;
    esac

    echo ""
    print_status "Monitoring complete! 📊"
    print_info "Check the generated report for detailed analysis"
}

main "$@"
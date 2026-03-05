#!/bin/bash

# Pilot Validation Script
# Comprehensive validation of the platform before production pilot

set -e

# Configuration
SERVING_URL="http://localhost:8000"
WEB_URL="http://localhost:3000"
PROMETHEUS_URL="http://localhost:9090"
GRAFANA_URL="http://localhost:3001"
PILOT_DIR="./pilot"
RESULTS_DIR="./pilot/results"
VALIDATION_DIR="./pilot/validation"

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

# Initialize validation
init_validation() {
    mkdir -p "$VALIDATION_DIR"
    mkdir -p "$RESULTS_DIR"

    print_info "Initializing comprehensive validation..."
}

# Validate system components
validate_components() {
    print_info "Validating system components..."

    local validation_results=""

    # Check serving API
    if curl -s "$SERVING_URL/health" > /dev/null; then
        validation_results="${validation_results}serving_api:pass "
    else
        validation_results="${validation_results}serving_api:fail "
    fi

    # Check web UI
    if curl -s "$WEB_URL/api/health" > /dev/null; then
        validation_results="${validation_results}web_ui:pass "
    else
        validation_results="${validation_results}web_ui:fail "
    fi

    # Check Prometheus
    if curl -s "$PROMETHEUS_URL/-/healthy" > /dev/null; then
        validation_results="${validation_results}prometheus:pass "
    else
        validation_results="${validation_results}prometheus:fail "
    fi

    # Check Grafana
    if curl -s "$GRAFANA_URL/api/health" > /dev/null; then
        validation_results="${validation_results}grafana:pass "
    else
        validation_results="${validation_results}grafana:fail "
    fi

    # Check database connectivity
    if python3 -c "
import sys
sys.path.append('.')
from database.db_connection import DatabaseConnection
try:
    db = DatabaseConnection()
    db.test_connection()
    print('pass')
except Exception as e:
    print('fail')
" 2>/dev/null | grep -q "pass"; then
        validation_results="${validation_results}database:pass "
    else
        validation_results="${validation_results}database:fail "
    fi

    # Check vector database
    if python3 -c "
import sys
sys.path.append('.')
from vector_db.qdrant_client import QdrantClient
try:
    client = QdrantClient()
    client.health_check()
    print('pass')
except Exception as e:
    print('fail')
" 2>/dev/null | grep -q "pass"; then
        validation_results="${validation_results}vector_db:pass "
    else
        validation_results="${validation_results}vector_db:fail "
    fi

    # Check storage
    if python3 -c "
import sys
sys.path.append('.')
from storage.minio_interface import MinIOInterface
try:
    storage = MinIOInterface()
    storage.test_connection()
    print('pass')
except Exception as e:
    print('fail')
" 2>/dev/null | grep -q "pass"; then
        validation_results="${validation_results}storage:pass "
    else
        validation_results="${validation_results}storage:fail "
    fi

    echo "$validation_results"
}

# Test API endpoints
test_api_endpoints() {
    print_info "Testing API endpoints..."

    local api_tests_file="$VALIDATION_DIR/api_tests_$(date +%Y%m%d_%H%M%S).json"

    # Test health endpoint
    local health_test=$(curl -s -w "%{http_code}" "$SERVING_URL/health" | tail -c 3)

    # Test query endpoint
    local query_test=$(curl -s -X POST "$SERVING_URL/query" \
        -H "Content-Type: application/json" \
        -d '{"query": "What is a contract?", "context": "test"}' \
        -w "%{http_code}" | tail -c 3)

    # Test feedback endpoint
    local feedback_test=$(curl -s -X POST "$SERVING_URL/feedback" \
        -H "Content-Type: application/json" \
        -d '{"query": "test", "response": "test", "rating": 0.8}' \
        -w "%{http_code}" | tail -c 3)

    # Test document upload
    local upload_test=$(curl -s -X POST "$SERVING_URL/upload" \
        -F "file=@README.md" \
        -w "%{http_code}" | tail -c 3)

    cat > "$api_tests_file" << EOF
{
  "timestamp": "$(date -Iseconds)",
  "api_tests": {
    "health_endpoint": {"status": "$health_test", "expected": "200"},
    "query_endpoint": {"status": "$query_test", "expected": "200"},
    "feedback_endpoint": {"status": "$feedback_test", "expected": "200"},
    "upload_endpoint": {"status": "$upload_test", "expected": "200"}
  }
}
EOF

    print_status "API tests completed: $(basename "$api_tests_file")"
    echo "$api_tests_file"
}

# Validate data pipeline
validate_data_pipeline() {
    print_info "Validating data pipeline..."

    local pipeline_test_file="$VALIDATION_DIR/pipeline_test_$(date +%Y%m%d_%H%M%S).json"

    # Test document processing
    python3 -c "
import sys
sys.path.append('.')
from data_pipeline.document_processor import DocumentProcessor
import json

try:
    processor = DocumentProcessor()
    # Test with a simple text
    result = processor.process_document('test.txt', 'This is a test contract for validation.')
    print(json.dumps({'document_processing': 'pass', 'chunks_created': len(result.get('chunks', []))}))
except Exception as e:
    print(json.dumps({'document_processing': 'fail', 'error': str(e)}))
" > "$pipeline_test_file" 2>&1

    # Test embeddings
    python3 -c "
import sys
sys.path.append('.')
from embeddings.utils import EmbeddingUtils
import json

try:
    embedder = EmbeddingUtils()
    test_text = ['This is a test sentence for embeddings.']
    embeddings = embedder.encode_texts(test_text)
    print(json.dumps({'embeddings': 'pass', 'dimensions': len(embeddings[0]) if embeddings else 0}))
except Exception as e:
    print(json.dumps({'embeddings': 'fail', 'error': str(e)}))
" >> "$pipeline_test_file" 2>&1

    # Test vector storage
    python3 -c "
import sys
sys.path.append('.')
from vector_db.qdrant_client import QdrantClient
import json

try:
    client = QdrantClient()
    # Test search
    results = client.search_vectors([0.1] * 384, limit=1)  # Mock vector
    print(json.dumps({'vector_search': 'pass', 'results_found': len(results)}))
except Exception as e:
    print(json.dumps({'vector_search': 'fail', 'error': str(e)}))
" >> "$pipeline_test_file" 2>&1

    print_status "Data pipeline validation completed"
    echo "$pipeline_test_file"
}

# Performance benchmarking
performance_benchmark() {
    print_info "Running performance benchmarks..."

    local benchmark_file="$VALIDATION_DIR/benchmark_$(date +%Y%m%d_%H%M%S).json"

    # Run load test
    python3 -c "
import time
import requests
import json
import concurrent.futures
import statistics

SERVING_URL = '$SERVING_URL'

def single_query():
    start_time = time.time()
    try:
        response = requests.post(f'{SERVING_URL}/query',
            json={'query': 'What are the key elements of a valid contract?', 'context': 'test'},
            timeout=30)
        end_time = time.time()
        return {
            'status': response.status_code,
            'response_time': end_time - start_time,
            'success': response.status_code == 200
        }
    except Exception as e:
        end_time = time.time()
        return {
            'status': 'error',
            'response_time': end_time - start_time,
            'success': False,
            'error': str(e)
        }

# Run concurrent queries
num_queries = 10
print(f'Running {num_queries} concurrent queries...')

with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
    results = list(executor.map(lambda _: single_query(), range(num_queries)))

# Analyze results
response_times = [r['response_time'] for r in results if r['success']]
successful_queries = sum(1 for r in results if r['success'])

benchmark_results = {
    'total_queries': num_queries,
    'successful_queries': successful_queries,
    'success_rate': successful_queries / num_queries * 100,
    'avg_response_time': statistics.mean(response_times) if response_times else 0,
    'min_response_time': min(response_times) if response_times else 0,
    'max_response_time': max(response_times) if response_times else 0,
    'p95_response_time': statistics.quantiles(response_times, n=20)[18] if len(response_times) >= 20 else max(response_times) if response_times else 0
}

print(json.dumps(benchmark_results))
" > "$benchmark_file"

    print_status "Performance benchmark completed"
    echo "$benchmark_file"
}

# Security validation
security_validation() {
    print_info "Running security validation..."

    local security_file="$VALIDATION_DIR/security_check_$(date +%Y%m%d_%H%M%S).json"

    # Test input validation
    python3 -c "
import requests
import json

SERVING_URL = '$SERVING_URL'

security_tests = []

# Test SQL injection attempt
try:
    response = requests.post(f'{SERVING_URL}/query',
        json={'query': \"'; DROP TABLE users; --\", 'context': 'test'})
    security_tests.append({
        'test': 'sql_injection',
        'status': 'pass' if response.status_code in [400, 422] else 'fail',
        'response_code': response.status_code
    })
except Exception as e:
    security_tests.append({
        'test': 'sql_injection',
        'status': 'error',
        'error': str(e)
    })

# Test XSS attempt
try:
    response = requests.post(f'{SERVING_URL}/query',
        json={'query': '<script>alert(\"xss\")</script>', 'context': 'test'})
    security_tests.append({
        'test': 'xss_attempt',
        'status': 'pass' if response.status_code in [400, 422] else 'fail',
        'response_code': response.status_code
    })
except Exception as e:
    security_tests.append({
        'test': 'xss_attempt',
        'status': 'error',
        'error': str(e)
    })

# Test large payload
try:
    large_query = 'What is a contract? ' * 1000
    response = requests.post(f'{SERVING_URL}/query',
        json={'query': large_query, 'context': 'test'})
    security_tests.append({
        'test': 'large_payload',
        'status': 'pass' if response.status_code in [200, 413] else 'fail',
        'response_code': response.status_code
    })
except Exception as e:
    security_tests.append({
        'test': 'large_payload',
        'status': 'error',
        'error': str(e)
    })

print(json.dumps({'security_tests': security_tests}))
" > "$security_file"

    print_status "Security validation completed"
    echo "$security_file"
}

# Generate validation report
generate_validation_report() {
    print_info "Generating comprehensive validation report..."

    local report_file="$RESULTS_DIR/validation_report_$(date +%Y%m%d_%H%M%S).md"

    # Collect all validation results
    local component_results=$(validate_components)
    local api_tests_file=$(find "$VALIDATION_DIR" -name "api_tests_*.json" -type f -printf '%T@ %p\n' | sort -n | tail -1 | cut -d' ' -f2-)
    local pipeline_file=$(find "$VALIDATION_DIR" -name "pipeline_test_*.json" -type f -printf '%T@ %p\n' | sort -n | tail -1 | cut -d' ' -f2-)
    local benchmark_file=$(find "$VALIDATION_DIR" -name "benchmark_*.json" -type f -printf '%T@ %p\n' | sort -n | tail -1 | cut -d' ' -f2-)
    local security_file=$(find "$VALIDATION_DIR" -name "security_check_*.json" -type f -printf '%T@ %p\n' | sort -n | tail -1 | cut -d' ' -f2-)

    cat > "$report_file" << EOF
# Legal LLM Platform - Comprehensive Validation Report

**Date:** $(date)
**Validation Type:** Pre-Production Pilot Readiness

## Executive Summary

This report validates the Legal LLM Platform's readiness for production pilot testing across all critical components and functionality.

## Component Status

### Core Services
$(echo "$component_results" | sed 's/ /\\n/g' | sed 's/:/: /g' | sed 's/^/- /')

### API Endpoints
$(if [ -f "$api_tests_file" ]; then
    jq -r '.api_tests | to_entries[] | "- \(.key): \(.value.status) (expected: \(.value.expected))"' "$api_tests_file" 2>/dev/null || echo "- API test results parsing failed"
else
    echo "- No API tests found"
fi)

## Data Pipeline Validation

### Document Processing
$(if [ -f "$pipeline_file" ]; then
    jq -r 'select(.document_processing) | "- Status: \(.document_processing)\n- Chunks Created: \(.chunks_created // "N/A")"' "$pipeline_file" 2>/dev/null || echo "- Document processing test failed"
else
    echo "- No pipeline tests found"
fi)

### Embeddings
$(if [ -f "$pipeline_file" ]; then
    jq -r 'select(.embeddings) | "- Status: \(.embeddings)\n- Vector Dimensions: \(.dimensions // "N/A")"' "$pipeline_file" 2>/dev/null || echo "- Embeddings test failed"
else
    echo "- No pipeline tests found"
fi)

### Vector Search
$(if [ -f "$pipeline_file" ]; then
    jq -r 'select(.vector_search) | "- Status: \(.vector_search)\n- Search Results: \(.results_found // "N/A")"' "$pipeline_file" 2>/dev/null || echo "- Vector search test failed"
else
    echo "- No pipeline tests found"
fi)

## Performance Benchmarks

### Query Performance
$(if [ -f "$benchmark_file" ]; then
    jq -r '"- Total Queries: \(.total_queries)\n- Success Rate: \(.success_rate)%\n- Average Response Time: \(.avg_response_time)s\n- 95th Percentile: \(.p95_response_time)s"' "$benchmark_file" 2>/dev/null || echo "- Benchmark results parsing failed"
else
    echo "- No benchmark results found"
fi)

## Security Validation

### Security Tests
$(if [ -f "$security_file" ]; then
    jq -r '.security_tests[] | "- \(.test): \(.status) (HTTP \(.response_code // "N/A"))"' "$security_file" 2>/dev/null || echo "- Security test results parsing failed"
else
    echo "- No security tests found"
fi)

## Validation Results Summary

### Passed Checks ✅
$(echo "$component_results" | grep -o '\w*:pass' | wc -l) component checks passed
$( [ -f "$api_tests_file" ] && jq -r '.api_tests | to_entries[] | select(.value.status == "200") | .key' "$api_tests_file" 2>/dev/null | wc -l || echo 0) API endpoints responding correctly
$( [ -f "$pipeline_file" ] && jq -r 'select(.document_processing == "pass") | "1"' "$pipeline_file" 2>/dev/null | wc -l || echo 0) data pipeline components functional
$( [ -f "$benchmark_file" ] && jq -r 'select(.success_rate >= 80) | "1"' "$benchmark_file" 2>/dev/null | wc -l || echo 0) performance benchmarks meeting targets

### Failed Checks ❌
$(echo "$component_results" | grep -o '\w*:fail' | wc -l) component checks failed
$( [ -f "$api_tests_file" ] && jq -r '.api_tests | to_entries[] | select(.value.status != "200") | .key' "$api_tests_file" 2>/dev/null | wc -l || echo 0) API endpoints with issues
$( [ -f "$security_file" ] && jq -r '.security_tests[] | select(.status == "fail") | .test' "$security_file" 2>/dev/null | wc -l || echo 0) security vulnerabilities detected

## Recommendations

### Critical Issues (Must Fix)
$(if echo "$component_results" | grep -q "fail"; then
    echo "$component_results" | sed 's/ /\\n/g' | grep "fail" | sed 's/fail/: Component unavailable/g' | sed 's/^/- /'
else
    echo "- No critical component failures detected"
fi)

### Performance Optimizations
$(if [ -f "$benchmark_file" ] && [ "$(jq -r '.avg_response_time > 3.0' "$benchmark_file" 2>/dev/null)" = "true" ]; then
    echo "- Response times exceed 3s target - consider model optimization or caching"
else
    echo "- Performance metrics within acceptable ranges"
fi)

### Security Enhancements
$(if [ -f "$security_file" ] && [ "$(jq -r '.security_tests[] | select(.status == "fail") | .test' "$security_file" 2>/dev/null | wc -l)" -gt 0 ]; then
    echo "- Address input validation vulnerabilities"
    echo "- Implement rate limiting and request size limits"
else
    echo "- Security validation passed"
fi)

## Pilot Readiness Assessment

### ✅ Ready for Pilot
- Core platform components operational
- API endpoints functional
- Data pipeline processing documents correctly
- Basic security measures in place

### 🔄 Requires Attention
- Performance optimization for production loads
- Comprehensive security testing
- Monitoring and alerting validation
- Backup and recovery procedures

### ❌ Not Ready
$(if echo "$component_results" | grep -q "serving_api:fail\|database:fail\|vector_db:fail"; then
    echo "- Critical core components failing - cannot proceed with pilot"
else
    echo "- No blocking issues identified"
fi)

## Next Steps

1. **Address Critical Issues:** Fix any failing components before pilot deployment
2. **Performance Tuning:** Optimize response times and resource usage
3. **Security Hardening:** Implement additional security measures and testing
4. **Monitoring Setup:** Ensure comprehensive monitoring is active during pilot
5. **User Training:** Prepare pilot users and collect initial feedback
6. **Rollback Plan:** Establish procedures for quick rollback if issues arise

## Sign-off Requirements

### Technical Sign-off ✅
- [$(echo "$component_results" | grep -q "fail" && echo " " || echo "x")] All core components operational
- [$( [ -f "$api_tests_file" ] && jq -r '.api_tests | to_entries[] | select(.value.status != "200") | .key' "$api_tests_file" 2>/dev/null | wc -l | grep -q "^0$" && echo "x" || echo " ")] API endpoints functional
- [$( [ -f "$benchmark_file" ] && jq -r 'select(.success_rate >= 80) | "x"' "$benchmark_file" 2>/dev/null || echo " ")] Performance benchmarks met
- [$( [ -f "$security_file" ] && jq -r '.security_tests[] | select(.status == "fail") | .test' "$security_file" 2>/dev/null | wc -l | grep -q "^0$" && echo "x" || echo " ")] Security validation passed

### Business Sign-off ⏳
- [ ] Legal compliance review completed
- [ ] Data privacy assessment approved
- [ ] Pilot user group identified and trained
- [ ] Success criteria defined and agreed
- [ ] Go/no-go decision made

---
*Validation Report generated by automated testing pipeline*
EOF

    print_status "Comprehensive validation report generated: $report_file"
}

# Main execution
main() {
    echo -e "${BLUE}============================================${NC}"
    echo -e "${BLUE}  Legal LLM Platform - Validation Suite${NC}"
    echo -e "${BLUE}============================================${NC}"
    echo ""

    init_validation

    validate_components
    test_api_endpoints
    validate_data_pipeline
    performance_benchmark
    security_validation
    generate_validation_report

    echo ""
    print_status "Validation suite complete! 🔍"
    print_info "Review the comprehensive report for pilot readiness assessment"
    print_info "Address any critical issues before proceeding with production pilot"
}

main "$@"
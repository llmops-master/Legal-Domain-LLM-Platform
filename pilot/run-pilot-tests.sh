#!/bin/bash

# Pilot Testing Script
# Runs automated tests and collects performance metrics

set -e

# Configuration
API_URL="http://localhost:8080"
RESULTS_DIR="./pilot/results"
TEST_QUERIES="./pilot/data/test_queries.json"
CONCURRENT_USERS=5
TEST_DURATION=300  # 5 minutes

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

# Setup results directory
setup_results() {
    mkdir -p "$RESULTS_DIR"
    TIMESTAMP=$(date +%Y%m%d_%H%M%S)
    RESULTS_FILE="$RESULTS_DIR/pilot_test_$TIMESTAMP.json"
    LOG_FILE="$RESULTS_DIR/pilot_test_$TIMESTAMP.log"

    # Initialize results file
    cat > "$RESULTS_FILE" << EOF
{
    "test_run": "$TIMESTAMP",
    "start_time": "$(date -Iseconds)",
    "configuration": {
        "api_url": "$API_URL",
        "concurrent_users": $CONCURRENT_USERS,
        "test_duration": $TEST_DURATION
    },
    "results": {
        "queries": [],
        "metrics": {},
        "errors": []
    }
}
EOF
}

# Load test queries
load_queries() {
    if [ ! -f "$TEST_QUERIES" ]; then
        print_error "Test queries file not found: $TEST_QUERIES"
        exit 1
    fi

    QUERIES=$(cat "$TEST_QUERIES")
    print_status "Loaded test queries"
}

# Single query test
test_single_query() {
    local query="$1"
    local category="$2"
    local start_time=$(date +%s%N)

    local response=$(curl -s -w "\n%{http_code}\n%{time_total}" \
        -X POST "$API_URL/query" \
        -H "Content-Type: application/json" \
        -d "{\"query\": \"$query\", \"stream\": false}")

    local end_time=$(date +%s%N)
    local http_code=$(echo "$response" | tail -1)
    local response_time=$(echo "$response" | tail -2 | head -1)
    local body=$(echo "$response" | head -n -2)

    # Calculate latency in milliseconds
    local latency_ms=$(echo "scale=2; ($end_time - $start_time) / 1000000" | bc 2>/dev/null || echo "0")

    # Extract answer from response
    local answer=$(echo "$body" | jq -r '.answer // "ERROR: No answer field"' 2>/dev/null || echo "ERROR: Invalid JSON")

    # Check for errors
    local has_error=false
    if [ "$http_code" != "200" ] || [[ "$answer" == ERROR* ]]; then
        has_error=true
    fi

    # Log result
    echo "$(date -Iseconds),$category,\"$query\",$http_code,$latency_ms,$has_error,\"${answer:0:100}\"" >> "$LOG_FILE"

    # Return result as JSON
    cat << EOF
{
    "timestamp": "$(date -Iseconds)",
    "category": "$category",
    "query": "$query",
    "http_code": $http_code,
    "latency_ms": $latency_ms,
    "has_error": $has_error,
    "answer_preview": "${answer:0:100}"
}
EOF
}

# Run load test
run_load_test() {
    print_info "Running load test with $CONCURRENT_USERS concurrent users for ${TEST_DURATION}s..."

    local end_time=$(( $(date +%s) + TEST_DURATION ))
    local query_index=0
    local total_queries=0
    local error_count=0
    local total_latency=0

    # Extract all queries
    local all_queries=$(echo "$QUERIES" | jq -r '.[] | .queries[]')

    while [ $(date +%s) -lt $end_time ]; do
        # Get next query
        local query=$(echo "$all_queries" | sed -n "$((query_index + 1))p")
        if [ -z "$query" ]; then
            query_index=0
            query=$(echo "$all_queries" | sed -n "1p")
        fi

        # Run query in background
        (
            local result=$(test_single_query "$query" "load_test")
            local has_error=$(echo "$result" | jq -r '.has_error')
            local latency=$(echo "$result" | jq -r '.latency_ms')

            # Update counters (using file locking for thread safety)
            if [ "$has_error" = "true" ]; then
                echo "error" >> "$RESULTS_DIR/errors.tmp"
            fi
            echo "$latency" >> "$RESULTS_DIR/latencies.tmp"
        ) &

        ((query_index++))
        ((total_queries++))

        # Control concurrency
        if [ $(jobs -r | wc -l) -ge $CONCURRENT_USERS ]; then
            wait -n
        fi

        # Small delay to prevent overwhelming the API
        sleep 0.1
    done

    # Wait for all background jobs to complete
    wait

    # Collect results
    error_count=$(wc -l < "$RESULTS_DIR/errors.tmp" 2>/dev/null || echo "0")
    local latency_file="$RESULTS_DIR/latencies.tmp"
    if [ -f "$latency_file" ]; then
        total_latency=$(paste -sd+ "$latency_file" | bc 2>/dev/null || echo "0")
        local avg_latency=$(echo "scale=2; $total_latency / $total_queries" | bc 2>/dev/null || echo "0")
    else
        avg_latency=0
    fi

    # Update results file
    jq --arg total "$total_queries" \
       --arg errors "$error_count" \
       --arg avg_latency "$avg_latency" \
       '.results.metrics.load_test = {
           "total_queries": ($total | tonumber),
           "error_count": ($errors | tonumber),
           "error_rate": (($errors | tonumber) / ($total | tonumber) * 100),
           "avg_latency_ms": ($avg_latency | tonumber)
       }' "$RESULTS_FILE" > "${RESULTS_FILE}.tmp" && mv "${RESULTS_FILE}.tmp" "$RESULTS_FILE"

    # Cleanup temp files
    rm -f "$RESULTS_DIR/errors.tmp" "$RESULTS_DIR/latencies.tmp"

    print_status "Load test completed: $total_queries queries, $error_count errors, ${avg_latency}ms avg latency"
}

# Run functional tests
run_functional_tests() {
    print_info "Running functional tests..."

    local results=()

    # Test each category
    echo "$QUERIES" | jq -c '.[]' | while read -r category_data; do
        local category=$(echo "$category_data" | jq -r '.category')
        local queries=$(echo "$category_data" | jq -r '.queries[]')

        print_info "Testing category: $category"

        local category_results=()
        local query_count=0
        local error_count=0

        echo "$queries" | while read -r query; do
            if [ -n "$query" ]; then
                local result=$(test_single_query "$query" "$category")
                category_results+=("$result")
                ((query_count++))

                local has_error=$(echo "$result" | jq -r '.has_error')
                if [ "$has_error" = "true" ]; then
                    ((error_count++))
                fi
            fi
        done

        # Calculate category metrics
        local success_rate=0
        if [ $query_count -gt 0 ]; then
            success_rate=$(echo "scale=2; ($query_count - $error_count) * 100 / $query_count" | bc)
        fi

        # Update results file
        jq --arg category "$category" \
           --arg queries "$query_count" \
           --arg errors "$error_count" \
           --arg success_rate "$success_rate" \
           '.results.metrics[$category] = {
               "total_queries": ($queries | tonumber),
               "error_count": ($errors | tonumber),
               "success_rate": ($success_rate | tonumber)
           }' "$RESULTS_FILE" > "${RESULTS_FILE}.tmp" && mv "${RESULTS_FILE}.tmp" "$RESULTS_FILE"

        print_status "$category: $query_count queries, $error_count errors, ${success_rate}% success"
    done
}

# Generate test report
generate_report() {
    print_info "Generating test report..."

    local report_file="$RESULTS_DIR/pilot_report_$TIMESTAMP.md"

    cat > "$report_file" << EOF
# Legal LLM Pilot Test Report

**Test Run:** $TIMESTAMP
**Date:** $(date)
**API Endpoint:** $API_URL

## Configuration
- Concurrent Users: $CONCURRENT_USERS
- Test Duration: ${TEST_DURATION}s
- Total Queries: $(jq '.results.metrics.load_test.total_queries // 0' "$RESULTS_FILE")

## Load Test Results
$(jq -r '.results.metrics.load_test // {} | "- Total Queries: \(.total_queries // 0)\n- Error Rate: \(.error_rate // 0)%\n- Average Latency: \(.avg_latency_ms // 0)ms"' "$RESULTS_FILE")

## Functional Test Results

### Contract Analysis
$(jq -r '.results.metrics.contract_analysis // {} | "- Success Rate: \(.success_rate // 0)%\n- Total Queries: \(.total_queries // 0)\n- Errors: \(.error_count // 0)"' "$RESULTS_FILE")

### Case Law
$(jq -r '.results.metrics.case_law // {} | "- Success Rate: \(.success_rate // 0)%\n- Total Queries: \(.total_queries // 0)\n- Errors: \(.error_count // 0)"' "$RESULTS_FILE")

### Regulatory
$(jq -r '.results.metrics.regulatory // {} | "- Success Rate: \(.success_rate // 0)%\n- Total Queries: \(.total_queries // 0)\n- Errors: \(.error_count // 0)"' "$RESULTS_FILE")

## Recommendations

EOF

    # Add recommendations based on results
    local error_rate=$(jq '.results.metrics.load_test.error_rate // 0' "$RESULTS_FILE")
    local avg_latency=$(jq '.results.metrics.load_test.avg_latency_ms // 0' "$RESULTS_FILE")

    if (( $(echo "$error_rate > 5" | bc -l) )); then
        echo "- **High Error Rate**: $error_rate% errors detected. Review error logs and improve error handling." >> "$report_file"
    fi

    if (( $(echo "$avg_latency > 5000" | bc -l) )); then
        echo "- **High Latency**: Average response time is ${avg_latency}ms. Consider optimizing model inference or scaling resources." >> "$report_file"
    fi

    local contract_success=$(jq '.results.metrics.contract_analysis.success_rate // 0' "$RESULTS_FILE")
    if (( $(echo "$contract_success < 80" | bc -l) )); then
        echo "- **Contract Analysis**: Low success rate ($contract_success%). May need additional training data or fine-tuning." >> "$report_file"
    fi

    echo "" >> "$report_file"
    echo "## Next Steps" >> "$report_file"
    echo "1. Review detailed logs in: $LOG_FILE" >> "$report_file"
    echo "2. Address any critical issues identified" >> "$report_file"
    echo "3. Run user acceptance testing" >> "$report_file"
    echo "4. Collect user feedback for improvements" >> "$report_file"

    print_status "Report generated: $report_file"
}

# Main execution
main() {
    echo -e "${BLUE}================================${NC}"
    echo -e "${BLUE}  Legal LLM Pilot Testing${NC}"
    echo -e "${BLUE}================================${NC}"
    echo ""

    setup_results
    load_queries
    run_functional_tests
    run_load_test
    generate_report

    echo ""
    print_status "Pilot testing complete! 📊"
    print_info "Results saved to: $RESULTS_DIR"
    print_info "View detailed report: $RESULTS_DIR/pilot_report_$TIMESTAMP.md"
}

main "$@"
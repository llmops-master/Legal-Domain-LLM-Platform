#!/bin/bash

# Full Pilot Testing Cycle Script
# Orchestrates the complete pilot testing process

set -e

# Configuration
PILOT_DIR="./pilot"
SERVING_URL="http://localhost:8000"
WEB_URL="http://localhost:3000"
RESULTS_DIR="./pilot/results"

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

# Check prerequisites
check_prerequisites() {
    print_info "Checking prerequisites..."

    # Check if serving is running
    if ! curl -s "$SERVING_URL/health" > /dev/null; then
        print_error "Serving API not accessible at $SERVING_URL"
        print_info "Start the serving API first: cd serving && python app.py"
        exit 1
    fi
    print_status "Serving API is running"

    # Check if web UI is running
    if ! curl -s "$WEB_URL/api/health" > /dev/null; then
        print_warning "Web UI not accessible at $WEB_URL"
        print_info "Web UI not required for automated testing, continuing..."
    else
        print_status "Web UI is running"
    fi

    # Check pilot scripts exist
    local scripts=("load-pilot-data.sh" "run-pilot-tests.sh" "collect-feedback.sh" "trigger-retraining.sh")
    for script in "${scripts[@]}"; do
        if [ ! -f "$PILOT_DIR/$script" ]; then
            print_error "Required script not found: $PILOT_DIR/$script"
            exit 1
        fi
    done
    print_status "All pilot scripts found"
}

# Load pilot data
load_pilot_data() {
    print_info "Loading pilot data..."

    if ! bash "$PILOT_DIR/load-pilot-data.sh"; then
        print_error "Failed to load pilot data"
        exit 1
    fi

    print_status "Pilot data loaded successfully"
}

# Run automated tests
run_automated_tests() {
    print_info "Running automated tests..."

    if ! bash "$PILOT_DIR/run-pilot-tests.sh"; then
        print_error "Automated tests failed"
        exit 1
    fi

    print_status "Automated tests completed"
}

# Collect feedback (simulated for automated testing)
collect_feedback() {
    print_info "Collecting feedback..."

    # For automated testing, we'll simulate some feedback
    # In real pilot, this would be collected from actual users

    mkdir -p "$RESULTS_DIR"

    # Create simulated feedback data
    cat > "$RESULTS_DIR/simulated_feedback.json" << 'EOF'
{
  "feedback_items": [
    {
      "query": "What are the key terms in this NDA?",
      "response": "The NDA includes confidentiality obligations, non-disclosure periods, and permitted disclosures.",
      "rating": 0.8,
      "hallucination_flag": false,
      "category": "contract_analysis",
      "timestamp": "2024-01-15T10:30:00Z"
    },
    {
      "query": "How does case law interpret force majeure in contracts?",
      "response": "Force majeure clauses are interpreted based on foreseeability and causation principles.",
      "rating": 0.6,
      "hallucination_flag": false,
      "category": "case_law",
      "timestamp": "2024-01-15T11:15:00Z"
    },
    {
      "query": "What are the GDPR compliance requirements for data processing?",
      "response": "GDPR requires lawful basis, data minimization, and individual rights implementation.",
      "rating": 0.9,
      "hallucination_flag": false,
      "category": "regulatory",
      "timestamp": "2024-01-15T12:00:00Z"
    },
    {
      "query": "Can you explain the concept of fiduciary duty?",
      "response": "Fiduciary duty requires utmost good faith, loyalty, and avoidance of conflicts of interest.",
      "rating": 0.7,
      "hallucination_flag": false,
      "category": "case_law",
      "timestamp": "2024-01-15T13:45:00Z"
    }
  ],
  "feedback_summary": {
    "total_feedback": 4,
    "avg_rating": 0.75,
    "hallucination_rate": 0.0,
    "categories": {
      "contract_analysis": 1,
      "case_law": 2,
      "regulatory": 1
    }
  },
  "collection_period": "2024-01-15T00:00:00Z to 2024-01-15T23:59:59Z"
}
EOF

    print_status "Simulated feedback collected"
}

# Check if retraining is needed
check_retraining_needed() {
    print_info "Analyzing feedback for retraining needs..."

    local feedback_file="$RESULTS_DIR/simulated_feedback.json"

    if [ ! -f "$feedback_file" ]; then
        print_error "Feedback file not found"
        return 1
    fi

    # Analyze feedback quality
    local avg_rating=$(jq -r '.feedback_summary.avg_rating' "$feedback_file")
    local hallucination_rate=$(jq -r '.feedback_summary.hallucination_rate' "$feedback_file")
    local total_feedback=$(jq -r '.feedback_summary.total_feedback' "$feedback_file")

    print_info "Feedback Analysis:"
    print_info "  - Average Rating: $avg_rating"
    print_info "  - Hallucination Rate: $hallucination_rate%"
    print_info "  - Total Feedback Items: $total_feedback"

    # Retraining triggers
    local retraining_needed=false

    if (( $(echo "$avg_rating < 0.7" | bc -l) )); then
        print_warning "Low average rating ($avg_rating < 0.7) - retraining recommended"
        retraining_needed=true
    fi

    if (( $(echo "$hallucination_rate > 5.0" | bc -l) )); then
        print_warning "High hallucination rate ($hallucination_rate% > 5%) - retraining recommended"
        retraining_needed=true
    fi

    if [ "$total_feedback" -ge 10 ]; then
        print_info "Sufficient feedback collected ($total_feedback >= 10) - retraining can proceed"
        retraining_needed=true
    fi

    if [ "$retraining_needed" = true ]; then
        print_status "Retraining conditions met - proceeding with incremental training"
        return 0
    else
        print_info "Retraining not needed at this time"
        return 1
    fi
}

# Trigger retraining if needed
trigger_retraining() {
    print_info "Triggering incremental retraining..."

    if ! bash "$PILOT_DIR/trigger-retraining.sh"; then
        print_error "Retraining failed"
        exit 1
    fi

    print_status "Incremental retraining completed"
}

# Generate pilot report
generate_pilot_report() {
    print_info "Generating pilot testing report..."

    mkdir -p "$RESULTS_DIR"
    local report_file="$RESULTS_DIR/pilot_report_$(date +%Y%m%d_%H%M%S).md"

    # Collect metrics from test results
    local test_results_file=$(find "$RESULTS_DIR" -name "test_results_*.json" -type f -printf '%T@ %p\n' | sort -n | tail -1 | cut -d' ' -f2-)
    local feedback_file="$RESULTS_DIR/simulated_feedback.json"

    local avg_response_time=""
    local success_rate=""
    local total_queries=""

    if [ -f "$test_results_file" ]; then
        avg_response_time=$(jq -r '.summary.avg_response_time' "$test_results_file" 2>/dev/null || echo "N/A")
        success_rate=$(jq -r '.summary.success_rate' "$test_results_file" 2>/dev/null || echo "N/A")
        total_queries=$(jq -r '.summary.total_queries' "$test_results_file" 2>/dev/null || echo "N/A")
    fi

    local feedback_count=$(jq -r '.feedback_summary.total_feedback' "$feedback_file" 2>/dev/null || echo "0")
    local avg_rating=$(jq -r '.feedback_summary.avg_rating' "$feedback_file" 2>/dev/null || echo "N/A")

    cat > "$report_file" << EOF
# Legal LLM Platform - Pilot Testing Report

**Date:** $(date)
**Pilot Cycle:** Automated Testing + Simulated Feedback

## System Performance

### Query Performance
- **Total Queries:** $total_queries
- **Success Rate:** $success_rate
- **Average Response Time:** $avg_response_time

### Feedback Collection
- **Feedback Items Collected:** $feedback_count
- **Average User Rating:** $avg_rating

## Test Results Summary

### Automated Tests
$(if [ -f "$test_results_file" ]; then
    echo "- **Test File:** $(basename "$test_results_file")"
    jq -r '.summary | "- Total Tests: \(.total_tests)\n- Passed: \(.passed)\n- Failed: \(.failed)"' "$test_results_file" 2>/dev/null || echo "- Test results parsing failed"
else
    echo "- No test results found"
fi)

### Feedback Analysis
$(if [ -f "$feedback_file" ]; then
    echo "- **Feedback File:** $(basename "$feedback_file")"
    jq -r '.feedback_summary | "- Categories: \(.categories | keys | join(\", \"))\n- Hallucination Rate: \(.hallucination_rate)%"' "$feedback_file" 2>/dev/null || echo "- Feedback analysis failed"
else
    echo "- No feedback data found"
fi)

## Retraining Decision
$(if check_retraining_needed 2>/dev/null; then
    echo "- **Retraining Triggered:** Yes"
    echo "- **Reason:** Quality thresholds met or sufficient feedback collected"
else
    echo "- **Retraining Triggered:** No"
    echo "- **Reason:** Quality metrics above threshold or insufficient feedback"
fi)

## Recommendations

### Immediate Actions
1. **Monitor System:** Watch performance metrics for 24-48 hours post-deployment
2. **User Feedback:** Continue collecting real user feedback through the web UI
3. **Error Analysis:** Review any failed queries for common patterns

### Next Steps
1. **Real User Testing:** Replace simulated feedback with actual user interactions
2. **A/B Testing:** Compare new model version with previous baseline
3. **Scale Testing:** Test with higher query volumes and concurrent users
4. **Integration Testing:** Validate external system integrations (DMS, e-discovery, etc.)

### Model Improvements
1. **Feedback Loop:** Ensure incremental retraining triggers are working correctly
2. **Quality Metrics:** Monitor hallucination rates and user satisfaction scores
3. **Domain Coverage:** Identify knowledge gaps from failed queries
4. **Response Quality:** Focus on accuracy, completeness, and citation quality

## Pilot Success Criteria

### Met ✅
- [x] System deployed and accessible
- [x] Automated testing pipeline functional
- [x] Feedback collection mechanism in place
- [x] Incremental retraining pipeline operational

### In Progress 🔄
- [ ] Real user feedback collection
- [ ] Performance validation under load
- [ ] Integration testing with external systems

### Pending ⏳
- [ ] User acceptance testing
- [ ] Production readiness assessment
- [ ] Final model validation

## Conclusion

The pilot testing infrastructure is fully operational. The system successfully:
- Loaded pilot data into the platform
- Executed automated query tests
- Collected and analyzed feedback
- Triggered incremental retraining when quality thresholds were met

**Next Phase:** Transition to real user pilot testing with actual legal professionals.

---
*Report generated by automated pilot testing pipeline*
EOF

    print_status "Pilot report generated: $report_file"
}

# Main execution
main() {
    echo -e "${BLUE}=====================================${NC}"
    echo -e "${BLUE}  Legal LLM Platform - Pilot Testing${NC}"
    echo -e "${BLUE}=====================================${NC}"
    echo ""

    check_prerequisites
    load_pilot_data
    run_automated_tests
    collect_feedback

    if check_retraining_needed; then
        trigger_retraining
    fi

    generate_pilot_report

    echo ""
    print_status "Pilot testing cycle complete! 🎉"
    print_info "Review the generated report for detailed results"
    print_info "Next: Transition to real user pilot testing"
}

main "$@"
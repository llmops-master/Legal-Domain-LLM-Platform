#!/bin/bash

# Feedback Collection Script
# Collects and analyzes user feedback for model improvement

set -e

# Configuration
API_URL="http://localhost:8080"
FEEDBACK_DIR="./pilot/feedback"
RESULTS_DIR="./pilot/results"
RETRAINING_THRESHOLD=10  # Minimum feedback items to trigger retraining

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

# Setup feedback collection
setup_feedback() {
    mkdir -p "$FEEDBACK_DIR"
    FEEDBACK_FILE="$FEEDBACK_DIR/feedback_$(date +%Y%m%d).json"

    if [ ! -f "$FEEDBACK_FILE" ]; then
        cat > "$FEEDBACK_FILE" << EOF
{
    "date": "$(date +%Y-%m-%d)",
    "feedback_items": [],
    "summary": {
        "total_feedback": 0,
        "avg_rating": 0,
        "hallucination_rate": 0,
        "common_issues": []
    }
}
EOF
    fi

    print_status "Feedback collection initialized"
}

# Collect feedback from API
collect_api_feedback() {
    print_info "Collecting feedback from API..."

    # Get feedback metrics from Prometheus
    local feedback_count=$(curl -s "http://localhost:9090/api/v1/query?query=serving_requests_total{endpoint=\"/feedback\",method=\"POST\"}" \
        | jq -r '.data.result[0].value[1]' 2>/dev/null || echo "0")

    print_status "Collected $feedback_count feedback items from API"
}

# Generate synthetic feedback for testing
generate_synthetic_feedback() {
    print_info "Generating synthetic feedback for testing..."

    local feedback_items=(
        '{"query":"What are the payment terms?","response":"Payment is due within 30 days","rating":0.8,"hallucination_flag":false,"comments":"Good answer but could be more detailed","category":"contract_analysis"}'
        '{"query":"What was the court ruling?","response":"The court ruled in favor of the plaintiff","rating":0.6,"hallucination_flag":true,"comments":"Answer contains incorrect information","category":"case_law"}'
        '{"query":"What are the compliance requirements?","response":"Must file quarterly reports","rating":0.9,"hallucination_flag":false,"comments":"Accurate and helpful","category":"regulatory"}'
        '{"query":"What is the termination clause?","response":"Either party can terminate with 30 days notice","rating":0.7,"hallucination_flag":false,"comments":"Missing some details about penalties","category":"contract_analysis"}'
        '{"query":"How does this affect similar cases?","response":"This creates binding precedent","rating":0.5,"hallucination_flag":true,"comments":"Overstates the precedent value","category":"case_law"}'
    )

    for item in "${feedback_items[@]}"; do
        # Add timestamp
        local feedback_with_timestamp=$(echo "$item" | jq --arg ts "$(date -Iseconds)" '.timestamp = $ts')

        # Append to feedback file
        jq --argjson item "$feedback_with_timestamp" '.feedback_items += [$item]' "$FEEDBACK_FILE" > "${FEEDBACK_FILE}.tmp"
        mv "${FEEDBACK_FILE}.tmp" "$FEEDBACK_FILE"
    done

    print_status "Generated ${#feedback_items[@]} synthetic feedback items"
}

# Analyze feedback
analyze_feedback() {
    print_info "Analyzing feedback data..."

    local total_feedback=$(jq '.feedback_items | length' "$FEEDBACK_FILE")
    local avg_rating=$(jq '[.feedback_items[].rating] | add / length' "$FEEDBACK_FILE" 2>/dev/null || echo "0")
    local hallucination_count=$(jq '[.feedback_items[] | select(.hallucination_flag == true)] | length' "$FEEDBACK_FILE")
    local hallucination_rate=0

    if [ "$total_feedback" -gt 0 ]; then
        hallucination_rate=$(echo "scale=2; $hallucination_count * 100 / $total_feedback" | bc)
    fi

    # Extract common issues from comments
    local common_issues=$(jq -r '.feedback_items[] | select(.comments != null and .comments != "") | .comments' "$FEEDBACK_FILE" | \
        tr '[:upper:]' '[:lower:]' | \
        grep -o '\b\w*\b' | \
        sort | uniq -c | sort -nr | head -10 | \
        jq -R -s 'split("\n") | map(select(. != "") | split(" ") | {(.[1]): (.[0] | tonumber)}) | add')

    # Update summary
    jq --arg total "$total_feedback" \
       --arg avg "$avg_rating" \
       --arg rate "$hallucination_rate" \
       --argjson issues "$common_issues" \
       '.summary = {
           "total_feedback": ($total | tonumber),
           "avg_rating": ($avg | tonumber),
           "hallucination_rate": ($rate | tonumber),
           "common_issues": $issues
       }' "$FEEDBACK_FILE" > "${FEEDBACK_FILE}.tmp" && mv "${FEEDBACK_FILE}.tmp" "$FEEDBACK_FILE"

    print_status "Analysis complete: $total_feedback feedback items, ${avg_rating} avg rating, ${hallucination_rate}% hallucination rate"
}

# Check if retraining should be triggered
check_retraining_trigger() {
    print_info "Checking retraining triggers..."

    local total_feedback=$(jq '.summary.total_feedback // 0' "$FEEDBACK_FILE")
    local avg_rating=$(jq '.summary.avg_rating // 0' "$FEEDBACK_FILE")
    local hallucination_rate=$(jq '.summary.hallucination_rate // 0' "$FEEDBACK_FILE")

    local should_retrain=false
    local reasons=()

    if [ "$total_feedback" -ge "$RETRAINING_THRESHOLD" ]; then
        should_retrain=true
        reasons+=("Sufficient feedback collected ($total_feedback items)")
    fi

    if (( $(echo "$avg_rating < 0.7" | bc -l) )); then
        should_retrain=true
        reasons+=("Low average rating ($avg_rating)")
    fi

    if (( $(echo "$hallucination_rate > 20" | bc -l) )); then
        should_retrain=true
        reasons+=("High hallucination rate ($hallucination_rate%)")
    fi

    if [ "$should_retrain" = true ]; then
        print_warning "Retraining triggered:"
        for reason in "${reasons[@]}"; do
            echo "  - $reason"
        done

        # Create retraining trigger file
        local trigger_file="$FEEDBACK_DIR/retraining_trigger_$(date +%Y%m%d_%H%M%S).json"
        jq --argjson reasons "$(printf '%s\n' "${reasons[@]}" | jq -R . | jq -s .)" \
           --arg timestamp "$(date -Iseconds)" \
           '{
               "trigger_timestamp": $timestamp,
               "reasons": $reasons,
               "feedback_summary": .summary
           }' "$FEEDBACK_FILE" > "$trigger_file"

        print_status "Retraining trigger created: $trigger_file"
        return 0
    else
        print_status "No retraining needed at this time"
        return 1
    fi
}

# Generate feedback report
generate_feedback_report() {
    print_info "Generating feedback report..."

    local report_file="$RESULTS_DIR/feedback_report_$(date +%Y%m%d_%H%M%S).md"

    cat > "$report_file" << EOF
# Legal LLM Feedback Analysis Report

**Date:** $(date)
**Feedback File:** $(basename "$FEEDBACK_FILE")

## Summary Statistics
$(jq -r '.summary | "- Total Feedback: \(.total_feedback)\n- Average Rating: \(.avg_rating)\n- Hallucination Rate: \(.hallucination_rate)%"' "$FEEDBACK_FILE")

## Category Breakdown

### Contract Analysis
$(jq -r '[.feedback_items[] | select(.category == "contract_analysis")] | length as $count | (map(.rating) | add / length) as $avg | "- Count: \($count)\n- Avg Rating: \($avg)"' "$FEEDBACK_FILE")

### Case Law
$(jq -r '[.feedback_items[] | select(.category == "case_law")] | length as $count | (map(.rating) | add / length) as $avg | "- Count: \($count)\n- Avg Rating: \($avg)"' "$FEEDBACK_FILE")

### Regulatory
$(jq -r '[.feedback_items[] | select(.category == "regulatory")] | length as $count | (map(.rating) | add / length) as $avg | "- Count: \($count)\n- Avg Rating: \($avg)"' "$FEEDBACK_FILE")

## Common Issues
$(jq -r '.summary.common_issues | to_entries[] | "- \(.key): \(.value) occurrences"' "$FEEDBACK_FILE" 2>/dev/null || echo "- No common issues identified")

## Recent Feedback Items
$(jq -r '.feedback_items[-5:][] | "- **\(.query)**\n  Rating: \(.rating), Hallucination: \(.hallucination_flag)\n  Comment: \(.comments // "No comment")\n"' "$FEEDBACK_FILE")

## Recommendations

EOF

    # Add recommendations based on analysis
    local avg_rating=$(jq '.summary.avg_rating // 0' "$FEEDBACK_FILE")
    local hallucination_rate=$(jq '.summary.hallucination_rate // 0' "$FEEDBACK_FILE")

    if (( $(echo "$avg_rating < 0.7" | bc -l) )); then
        echo "- **Improve Response Quality**: Average rating is low ($avg_rating). Consider fine-tuning on domain-specific data." >> "$report_file"
    fi

    if (( $(echo "$hallucination_rate > 15" | bc -l) )); then
        echo "- **Reduce Hallucinations**: High hallucination rate ($hallucination_rate%). Implement better fact-checking and source verification." >> "$report_file"
    fi

    local contract_feedback=$(jq '[.feedback_items[] | select(.category == "contract_analysis")] | length' "$FEEDBACK_FILE")
    if [ "$contract_feedback" -lt 5 ]; then
        echo "- **More Contract Feedback Needed**: Only $contract_feedback contract analysis feedback items. Collect more diverse contract queries." >> "$report_file"
    fi

    echo "" >> "$report_file"
    echo "## Next Steps" >> "$report_file"
    echo "1. Review detailed feedback in: $FEEDBACK_FILE" >> "$report_file"
    echo "2. Address critical issues identified" >> "$report_file"
    echo "3. Implement improvements and re-test" >> "$report_file"
    echo "4. Continue collecting feedback for continuous improvement" >> "$report_file"

    print_status "Feedback report generated: $report_file"
}

# Main execution
main() {
    echo -e "${BLUE}================================${NC}"
    echo -e "${BLUE}  Legal LLM Feedback Collection${NC}"
    echo -e "${BLUE}================================${NC}"
    echo ""

    setup_feedback
    collect_api_feedback
    generate_synthetic_feedback
    analyze_feedback
    generate_feedback_report

    if check_retraining_trigger; then
        print_info "Run retraining: ./pilot/trigger-retraining.sh"
    fi

    echo ""
    print_status "Feedback collection complete! 📝"
    print_info "Feedback saved to: $FEEDBACK_FILE"
}

main "$@"
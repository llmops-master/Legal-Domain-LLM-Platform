#!/bin/bash

# Pilot Data Loading Script
# Loads sample legal documents for pilot testing

set -e

# Configuration
API_URL="http://localhost:8080"
DATA_DIR="./pilot/data"
BATCH_SIZE=10

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

# Wait for API to be ready
wait_for_api() {
    print_info "Waiting for API to be ready..."
    for i in {1..30}; do
        if curl -s "$API_URL/health" | jq -e '.status == "ok"' &>/dev/null; then
            print_status "API is ready"
            return 0
        fi
        sleep 2
    done
    echo "API not ready after 60 seconds"
    exit 1
}

# Load contract documents
load_contracts() {
    print_info "Loading contract documents..."

    local count=0
    for file in "$DATA_DIR/contracts"/*.txt; do
        if [ -f "$file" ]; then
            local filename=$(basename "$file" .txt)
            local content=$(cat "$file")

            # Extract metadata from filename (format: jurisdiction-practice_type-company-year.txt)
            IFS='-' read -r jurisdiction practice_type company year <<< "$filename"

            curl -s -X POST "$API_URL/ingest" \
                -H "Content-Type: application/json" \
                -d "{
                    \"document_id\": \"$filename\",
                    \"text\": $(jq -Rs . <<< "$content"),
                    \"jurisdiction\": \"$jurisdiction\",
                    \"practice_area\": \"$practice_type\",
                    \"document_type\": \"contract\"
                }" | jq -e '.status == "success"' &>/dev/null

            if [ $? -eq 0 ]; then
                print_status "Loaded contract: $filename"
                ((count++))
            else
                print_warning "Failed to load contract: $filename"
            fi
        fi
    done

    print_status "Loaded $count contract documents"
}

# Load case law documents
load_case_law() {
    print_info "Loading case law documents..."

    local count=0
    for file in "$DATA_DIR/case_law"/*.txt; do
        if [ -f "$file" ]; then
            local filename=$(basename "$file" .txt)
            local content=$(cat "$file")

            # Extract metadata from filename (format: court-year-case_number.txt)
            IFS='-' read -r court year case_number <<< "$filename"

            curl -s -X POST "$API_URL/ingest" \
                -H "Content-Type: application/json" \
                -d "{
                    \"document_id\": \"$filename\",
                    \"text\": $(jq -Rs . <<< "$content"),
                    \"jurisdiction\": \"$court\",
                    \"practice_area\": \"litigation\",
                    \"document_type\": \"case_law\"
                }" | jq -e '.status == "success"' &>/dev/null

            if [ $? -eq 0 ]; then
                print_status "Loaded case: $filename"
                ((count++))
            else
                print_warning "Failed to load case: $filename"
            fi
        fi
    done

    print_status "Loaded $count case law documents"
}

# Load regulatory documents
load_regulatory() {
    print_info "Loading regulatory documents..."

    local count=0
    for file in "$DATA_DIR/regulatory"/*.txt; do
        if [ -f "$file" ]; then
            local filename=$(basename "$file" .txt)
            local content=$(cat "$file")

            curl -s -X POST "$API_URL/ingest" \
                -H "Content-Type: application/json" \
                -d "{
                    \"document_id\": \"$filename\",
                    \"text\": $(jq -Rs . <<< "$content"),
                    \"jurisdiction\": \"federal\",
                    \"practice_area\": \"regulatory\",
                    \"document_type\": \"regulation\"
                }" | jq -e '.status == "success"' &>/dev/null

            if [ $? -eq 0 ]; then
                print_status "Loaded regulation: $filename"
                ((count++))
            else
                print_warning "Failed to load regulation: $filename"
            fi
        fi
    done

    print_status "Loaded $count regulatory documents"
}

# Generate test queries
generate_test_queries() {
    print_info "Generating test queries..."

    cat > "$DATA_DIR/test_queries.json" << 'EOF'
[
    {
        "category": "contract_analysis",
        "queries": [
            "What are the key payment terms in this agreement?",
            "What is the termination clause?",
            "Are there any force majeure provisions?",
            "What are the confidentiality obligations?",
            "What is the governing law?"
        ]
    },
    {
        "category": "case_law",
        "queries": [
            "What was the court's holding in this case?",
            "What legal principles were applied?",
            "How does this decision affect similar cases?",
            "What remedies were awarded?",
            "What jurisdiction was this decided in?"
        ]
    },
    {
        "category": "regulatory",
        "queries": [
            "What are the compliance requirements?",
            "What penalties apply for violations?",
            "How often must reports be filed?",
            "What are the disclosure obligations?",
            "What exemptions are available?"
        ]
    }
]
EOF

    print_status "Generated test queries file"
}

# Validate data loading
validate_loading() {
    print_info "Validating data loading..."

    # Test a few queries
    local test_queries=(
        "What are the key terms of a service agreement?"
        "What was the Supreme Court's decision in contract disputes?"
        "What are the SEC disclosure requirements?"
    )

    for query in "${test_queries[@]}"; do
        print_info "Testing query: $query"
        curl -s -X POST "$API_URL/query" \
            -H "Content-Type: application/json" \
            -d "{\"query\": \"$query\", \"stream\": false}" | jq '.answer' | head -c 200
        echo "..."
    done

    print_status "Data loading validation complete"
}

# Main execution
main() {
    echo -e "${BLUE}================================${NC}"
    echo -e "${BLUE}  Legal LLM Pilot Data Loading${NC}"
    echo -e "${BLUE}================================${NC}"
    echo ""

    # Check if data directory exists
    if [ ! -d "$DATA_DIR" ]; then
        print_warning "Data directory $DATA_DIR not found. Creating sample data..."
        mkdir -p "$DATA_DIR/contracts" "$DATA_DIR/case_law" "$DATA_DIR/regulatory"

        # Create sample contract
        cat > "$DATA_DIR/contracts/us-corporate-techcorp-2023.txt" << 'EOF'
SERVICE AGREEMENT

This Service Agreement (the "Agreement") is entered into as of January 1, 2023, by and between TechCorp Inc., a Delaware corporation ("Provider"), and ClientCorp LLC, a California limited liability company ("Client").

1. SERVICES
Provider shall provide software development and consulting services to Client as described in Exhibit A.

2. COMPENSATION
Client shall pay Provider $150,000 for the services, payable in monthly installments of $12,500.

3. TERM AND TERMINATION
This Agreement commences on the effective date and continues for 12 months unless terminated earlier.

4. CONFIDENTIALITY
Each party agrees to maintain the confidentiality of the other's proprietary information.

5. GOVERNING LAW
This Agreement shall be governed by the laws of the State of California.
EOF

        # Create sample case law
        cat > "$DATA_DIR/case_law/supreme_court-2022-12345.txt" << 'EOF'
SUPREME COURT OF THE UNITED STATES
TechCorp Inc. v. ClientCorp LLC

Justice Roberts delivered the opinion of the Court.

The question presented is whether software development agreements are subject to the same interpretation rules as traditional service contracts.

We hold that software development agreements are interpreted under general contract law principles, giving effect to the plain meaning of the terms.

The judgment of the Court of Appeals is affirmed.
EOF

        # Create sample regulation
        cat > "$DATA_DIR/regulatory/sec_disclosure.txt" << 'EOF'
SECURITIES AND EXCHANGE COMMISSION
Regulation S-K

Item 601. Exhibits

(a) The following exhibits must be filed as part of registration statements and reports:

(1) Copies of charters and bylaws
(2) Instruments defining rights of security holders
(3) Legal opinions and consents
(4) Subsidiaries and affiliates
(5) Financial statements and schedules

(b) Exhibits must be filed electronically through EDGAR.

(c) Amendments must be filed within 5 business days.
EOF

        print_status "Created sample data files"
    fi

    wait_for_api
    load_contracts
    load_case_law
    load_regulatory
    generate_test_queries
    validate_loading

    echo ""
    print_status "Pilot data loading complete! 🎉"
    print_info "Next steps:"
    echo "  1. Run pilot user testing: ./pilot/run-pilot-tests.sh"
    echo "  2. Collect feedback: ./pilot/collect-feedback.sh"
    echo "  3. Trigger retraining: ./pilot/trigger-retraining.sh"
}

main "$@"
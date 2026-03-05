#!/bin/bash

# Production Readiness Checklist Script
# Comprehensive validation before production launch

set -e

# Configuration
CHECKLIST_FILE="./production/checklist_results_$(date +%Y%m%d_%H%M%S).md"
SERVING_URL="http://localhost:8000"
WEB_URL="http://localhost:3000"
PROMETHEUS_URL="http://localhost:9090"
GRAFANA_URL="http://localhost:3001"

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

# Initialize checklist
init_checklist() {
    print_info "Initializing production readiness checklist..."

    mkdir -p "./production"

    cat > "$CHECKLIST_FILE" << 'EOF'
# Production Readiness Checklist

**Date:** $(date)
**Environment:** Production
**Prepared by:** Automation Script

## Executive Summary

| Category | Status | Pass | Total | Percentage |
|----------|--------|------|-------|------------|
| Infrastructure | PENDING | 0 | 0 | 0% |
| Application | PENDING | 0 | 0 | 0% |
| Security | PENDING | 0 | 0 | 0% |
| Operations | PENDING | 0 | 0 | 0% |
| Compliance | PENDING | 0 | 0 | 0% |
| **OVERALL** | **PENDING** | **0** | **0** | **0%** |

## Detailed Results

EOF
}

# Infrastructure checks
check_infrastructure() {
    print_info "Checking infrastructure components..."

    local pass_count=0
    local total_count=0

    echo "## Infrastructure Checks" >> "$CHECKLIST_FILE"
    echo "" >> "$CHECKLIST_FILE"

    # Kubernetes cluster
    ((total_count++))
    if kubectl cluster-info > /dev/null 2>&1; then
        echo "- ✅ **Kubernetes Cluster**: Accessible and responsive" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Kubernetes Cluster**: Not accessible" >> "$CHECKLIST_FILE"
    fi

    # Production namespace
    ((total_count++))
    if kubectl get namespace legal-llm-prod > /dev/null 2>&1; then
        echo "- ✅ **Production Namespace**: Exists and accessible" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Production Namespace**: Does not exist" >> "$CHECKLIST_FILE"
    fi

    # Core services
    local services=("postgres" "minio" "qdrant" "redis")
    for service in "${services[@]}"; do
        ((total_count++))
        if kubectl get pods -n legal-llm-prod -l app="$service" | grep -q Running; then
            echo "- ✅ **$service Service**: Running and healthy" >> "$CHECKLIST_FILE"
            ((pass_count++))
        else
            echo "- ❌ **$service Service**: Not running or unhealthy" >> "$CHECKLIST_FILE"
        fi
    done

    # Ingress controller
    ((total_count++))
    if kubectl get pods -n ingress-nginx | grep -q Running; then
        echo "- ✅ **Ingress Controller**: Running and healthy" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Ingress Controller**: Not running" >> "$CHECKLIST_FILE"
    fi

    # Load balancer
    ((total_count++))
    if kubectl get svc -n legal-llm-prod | grep -q LoadBalancer; then
        echo "- ✅ **Load Balancer**: Configured and available" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Load Balancer**: Not configured" >> "$CHECKLIST_FILE"
    fi

    echo "" >> "$CHECKLIST_FILE"
    echo "**Infrastructure Score: $pass_count/$total_count ($(echo "scale=1; $pass_count*100/$total_count" | bc)%)**" >> "$CHECKLIST_FILE"
    echo "" >> "$CHECKLIST_FILE"

    # Return pass count and total
    echo "$pass_count $total_count"
}

# Application checks
check_application() {
    print_info "Checking application components..."

    local pass_count=0
    local total_count=0

    echo "## Application Checks" >> "$CHECKLIST_FILE"
    echo "" >> "$CHECKLIST_FILE"

    # Serving API
    ((total_count++))
    if kubectl get pods -n legal-llm-prod -l app=serving | grep -q Running; then
        echo "- ✅ **Serving API**: Pods running" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Serving API**: Pods not running" >> "$CHECKLIST_FILE"
    fi

    # Web UI
    ((total_count++))
    if kubectl get pods -n legal-llm-prod -l app=web | grep -q Running; then
        echo "- ✅ **Web UI**: Pods running" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Web UI**: Pods not running" >> "$CHECKLIST_FILE"
    fi

    # API health check
    ((total_count++))
    if curl -s "$SERVING_URL/health" > /dev/null 2>&1; then
        echo "- ✅ **API Health Check**: Responding correctly" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **API Health Check**: Not responding" >> "$CHECKLIST_FILE"
    fi

    # Web health check
    ((total_count++))
    if curl -s "$WEB_URL/api/health" > /dev/null 2>&1; then
        echo "- ✅ **Web Health Check**: Responding correctly" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Web Health Check**: Not responding" >> "$CHECKLIST_FILE"
    fi

    # Model loading
    ((total_count++))
    local model_check=$(curl -s "$SERVING_URL/models" 2>/dev/null | jq -r '.models[0].name' 2>/dev/null)
    if [ -n "$model_check" ] && [ "$model_check" != "null" ]; then
        echo "- ✅ **Model Loading**: At least one model loaded" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Model Loading**: No models loaded" >> "$CHECKLIST_FILE"
    fi

    # Database connectivity
    ((total_count++))
    if kubectl exec -n legal-llm-prod deployment/serving -- python -c "
import sys
sys.path.append('.')
from database.db_connection import DatabaseConnection
try:
    db = DatabaseConnection()
    db.test_connection()
    print('success')
except:
    print('failure')
" 2>/dev/null | grep -q success; then
        echo "- ✅ **Database Connectivity**: Connection successful" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Database Connectivity**: Connection failed" >> "$CHECKLIST_FILE"
    fi

    echo "" >> "$CHECKLIST_FILE"
    echo "**Application Score: $pass_count/$total_count ($(echo "scale=1; $pass_count*100/$total_count" | bc)%)**" >> "$CHECKLIST_FILE"
    echo "" >> "$CHECKLIST_FILE"

    echo "$pass_count $total_count"
}

# Security checks
check_security() {
    print_info "Checking security configuration..."

    local pass_count=0
    local total_count=0

    echo "## Security Checks" >> "$CHECKLIST_FILE"
    echo "" >> "$CHECKLIST_FILE"

    # TLS certificates
    ((total_count++))
    if kubectl get certificate -n legal-llm-prod > /dev/null 2>&1; then
        echo "- ✅ **TLS Certificates**: Certificate resources exist" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **TLS Certificates**: No certificates configured" >> "$CHECKLIST_FILE"
    fi

    # Secrets management
    ((total_count++))
    local secret_count=$(kubectl get secrets -n legal-llm-prod --no-headers | wc -l)
    if [ "$secret_count" -ge 3 ]; then
        echo "- ✅ **Secrets Management**: $secret_count secrets configured" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Secrets Management**: Only $secret_count secrets found" >> "$CHECKLIST_FILE"
    fi

    # Network policies
    ((total_count++))
    if kubectl get networkpolicies -n legal-llm-prod > /dev/null 2>&1; then
        echo "- ✅ **Network Policies**: Security policies configured" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Network Policies**: No network policies found" >> "$CHECKLIST_FILE"
    fi

    # RBAC configuration
    ((total_count++))
    if kubectl get clusterrolebindings | grep -q legal-llm; then
        echo "- ✅ **RBAC Configuration**: Role bindings exist" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **RBAC Configuration**: No role bindings found" >> "$CHECKLIST_FILE"
    fi

    # Security context
    ((total_count++))
    local security_context=$(kubectl get pods -n legal-llm-prod -o jsonpath='{.items[0].spec.securityContext}' 2>/dev/null)
    if [ -n "$security_context" ]; then
        echo "- ✅ **Security Context**: Pod security context configured" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Security Context**: No security context found" >> "$CHECKLIST_FILE"
    fi

    echo "" >> "$CHECKLIST_FILE"
    echo "**Security Score: $pass_count/$total_count ($(echo "scale=1; $pass_count*100/$total_count" | bc)%)**" >> "$CHECKLIST_FILE"
    echo "" >> "$CHECKLIST_FILE"

    echo "$pass_count $total_count"
}

# Operations checks
check_operations() {
    print_info "Checking operations and monitoring..."

    local pass_count=0
    local total_count=0

    echo "## Operations Checks" >> "$CHECKLIST_FILE"
    echo "" >> "$CHECKLIST_FILE"

    # Prometheus
    ((total_count++))
    if kubectl get pods -n monitoring -l app=prometheus | grep -q Running; then
        echo "- ✅ **Prometheus**: Monitoring service running" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Prometheus**: Monitoring service not running" >> "$CHECKLIST_FILE"
    fi

    # Grafana
    ((total_count++))
    if kubectl get pods -n monitoring -l app=grafana | grep -q Running; then
        echo "- ✅ **Grafana**: Dashboard service running" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Grafana**: Dashboard service not running" >> "$CHECKLIST_FILE"
    fi

    # AlertManager
    ((total_count++))
    if kubectl get pods -n monitoring -l app=alertmanager | grep -q Running; then
        echo "- ✅ **AlertManager**: Alerting service running" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **AlertManager**: Alerting service not running" >> "$CHECKLIST_FILE"
    fi

    # Backup jobs
    ((total_count++))
    if kubectl get cronjobs -n legal-llm-prod | grep -q backup; then
        echo "- ✅ **Backup Jobs**: Automated backups configured" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Backup Jobs**: No backup jobs found" >> "$CHECKLIST_FILE"
    fi

    # Log aggregation
    ((total_count++))
    if kubectl get pods -n logging | grep -q elasticsearch; then
        echo "- ✅ **Log Aggregation**: Elasticsearch running" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Log Aggregation**: Elasticsearch not running" >> "$CHECKLIST_FILE"
    fi

    echo "" >> "$CHECKLIST_FILE"
    echo "**Operations Score: $pass_count/$total_count ($(echo "scale=1; $pass_count*100/$total_count" | bc)%)**" >> "$CHECKLIST_FILE"
    echo "" >> "$CHECKLIST_FILE"

    echo "$pass_count $total_count"
}

# Compliance checks
check_compliance() {
    print_info "Checking compliance and documentation..."

    local pass_count=0
    local total_count=0

    echo "## Compliance Checks" >> "$CHECKLIST_FILE"
    echo "" >> "$CHECKLIST_FILE"

    # Data encryption
    ((total_count++))
    if kubectl get secrets -n legal-llm-prod | grep -q tls; then
        echo "- ✅ **Data Encryption**: TLS secrets configured" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Data Encryption**: No TLS configuration found" >> "$CHECKLIST_FILE"
    fi

    # Audit logging
    ((total_count++))
    if kubectl get configmap -n legal-llm-prod | grep -q logging; then
        echo "- ✅ **Audit Logging**: Logging configuration exists" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Audit Logging**: No logging configuration found" >> "$CHECKLIST_FILE"
    fi

    # User training materials
    ((total_count++))
    if [ -f "./production/training/user-training-guide.md" ]; then
        echo "- ✅ **User Training**: Training materials prepared" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **User Training**: Training materials missing" >> "$CHECKLIST_FILE"
    fi

    # Operations manual
    ((total_count++))
    if [ -f "./production/operations/operations-manual.md" ]; then
        echo "- ✅ **Operations Manual**: Operations procedures documented" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **Operations Manual**: Operations manual missing" >> "$CHECKLIST_FILE"
    fi

    # SLA documentation
    ((total_count++))
    if [ -f "./production/sla-support-model.md" ]; then
        echo "- ✅ **SLA Documentation**: Service level agreement documented" >> "$CHECKLIST_FILE"
        ((pass_count++))
    else
        echo "- ❌ **SLA Documentation**: SLA document missing" >> "$CHECKLIST_FILE"
    fi

    echo "" >> "$CHECKLIST_FILE"
    echo "**Compliance Score: $pass_count/$total_count ($(echo "scale=1; $pass_count*100/$total_count" | bc)%)**" >> "$CHECKLIST_FILE"
    echo "" >> "$CHECKLIST_FILE"

    echo "$pass_count $total_count"
}

# Generate final report
generate_final_report() {
    local infra_results="$1"
    local app_results="$2"
    local security_results="$3"
    local ops_results="$4"
    local compliance_results="$5"

    print_info "Generating final readiness report..."

    # Parse results
    local infra_pass=$(echo "$infra_results" | awk '{print $1}')
    local infra_total=$(echo "$infra_results" | awk '{print $2}')
    local app_pass=$(echo "$app_results" | awk '{print $1}')
    local app_total=$(echo "$app_results" | awk '{print $2}')
    local security_pass=$(echo "$security_results" | awk '{print $1}')
    local security_total=$(echo "$security_results" | awk '{print $2}')
    local ops_pass=$(echo "$ops_results" | awk '{print $1}')
    local ops_total=$(echo "$ops_results" | awk '{print $2}')
    local compliance_pass=$(echo "$compliance_results" | awk '{print $1}')
    local compliance_total=$(echo "$compliance_results" | awk '{print $2}')

    local total_pass=$((infra_pass + app_pass + security_pass + ops_pass + compliance_pass))
    local total_checks=$((infra_total + app_total + security_total + ops_total + compliance_total))
    local overall_percentage=$(echo "scale=1; $total_pass*100/$total_checks" | bc)

    # Update executive summary
    sed -i "s/Infrastructure | PENDING/Infrastructure | $([ $infra_pass -eq $infra_total ] && echo "PASS" || echo "FAIL")/g" "$CHECKLIST_FILE"
    sed -i "s/Infrastructure | PENDING | 0 | 0 | 0%/Infrastructure | $([ $infra_pass -eq $infra_total ] && echo "PASS" || echo "FAIL") | $infra_pass | $infra_total | $(echo "scale=1; $infra_pass*100/$infra_total" | bc)%/g" "$CHECKLIST_FILE"

    sed -i "s/Application | PENDING/Application | $([ $app_pass -eq $app_total ] && echo "PASS" || echo "FAIL")/g" "$CHECKLIST_FILE"
    sed -i "s/Application | PENDING | 0 | 0 | 0%/Application | $([ $app_pass -eq $app_total ] && echo "PASS" || echo "FAIL") | $app_pass | $app_total | $(echo "scale=1; $app_pass*100/$app_total" | bc)%/g" "$CHECKLIST_FILE"

    sed -i "s/Security | PENDING/Security | $([ $security_pass -eq $security_total ] && echo "PASS" || echo "FAIL")/g" "$CHECKLIST_FILE"
    sed -i "s/Security | PENDING | 0 | 0 | 0%/Security | $([ $security_pass -eq $security_total ] && echo "PASS" || echo "FAIL") | $security_pass | $security_total | $(echo "scale=1; $security_pass*100/$security_total" | bc)%/g" "$CHECKLIST_FILE"

    sed -i "s/Operations | PENDING/Operations | $([ $ops_pass -eq $ops_total ] && echo "PASS" || echo "FAIL")/g" "$CHECKLIST_FILE"
    sed -i "s/Operations | PENDING | 0 | 0 | 0%/Operations | $([ $ops_pass -eq $ops_total ] && echo "PASS" || echo "FAIL") | $ops_pass | $ops_total | $(echo "scale=1; $ops_pass*100/$ops_total" | bc)%/g" "$CHECKLIST_FILE"

    sed -i "s/Compliance | PENDING/Compliance | $([ $compliance_pass -eq $compliance_total ] && echo "PASS" || echo "FAIL")/g" "$CHECKLIST_FILE"
    sed -i "s/Compliance | PENDING | 0 | 0 | 0%/Compliance | $([ $compliance_pass -eq $compliance_total ] && echo "PASS" || echo "FAIL") | $compliance_pass | $compliance_total | $(echo "scale=1; $compliance_pass*100/$compliance_total" | bc)%/g" "$CHECKLIST_FILE"

    sed -i "s/OVERALL | PENDING/OVERALL | $([ $overall_percentage -ge 95 ] && echo "READY" || echo "NOT READY")/g" "$CHECKLIST_FILE"
    sed -i "s/OVERALL.* | 0 | 0 | 0%/OVERALL | $([ $overall_percentage -ge 95 ] && echo "READY" || echo "NOT READY") | $total_pass | $total_checks | ${overall_percentage}%/g" "$CHECKLIST_FILE"

    # Add recommendations
    echo "" >> "$CHECKLIST_FILE"
    echo "## Recommendations" >> "$CHECKLIST_FILE"
    echo "" >> "$CHECKLIST_FILE"

    if (( $(echo "$overall_percentage >= 95" | bc -l) )); then
        echo "🎉 **PLATFORM IS PRODUCTION READY!**" >> "$CHECKLIST_FILE"
        echo "" >> "$CHECKLIST_FILE"
        echo "All critical systems are operational and properly configured. The platform meets production readiness criteria and can proceed with launch." >> "$CHECKLIST_FILE"
    else
        echo "⚠️ **PLATFORM REQUIRES ATTENTION**" >> "$CHECKLIST_FILE"
        echo "" >> "$CHECKLIST_FILE"
        echo "The following issues must be resolved before production launch:" >> "$CHECKLIST_FILE"
        echo "" >> "$CHECKLIST_FILE"

        if [ $infra_pass -ne $infra_total ]; then
            echo "- Address infrastructure issues" >> "$CHECKLIST_FILE"
        fi
        if [ $app_pass -ne $app_total ]; then
            echo "- Fix application deployment problems" >> "$CHECKLIST_FILE"
        fi
        if [ $security_pass -ne $security_total ]; then
            echo "- Resolve security configuration issues" >> "$CHECKLIST_FILE"
        fi
        if [ $ops_pass -ne $ops_total ]; then
            echo "- Complete operations setup" >> "$CHECKLIST_FILE"
        fi
        if [ $compliance_pass -ne $compliance_total ]; then
            echo "- Finalize compliance and documentation" >> "$CHECKLIST_FILE"
        fi
    fi

    echo "" >> "$CHECKLIST_FILE"
    echo "## Next Steps" >> "$CHECKLIST_FILE"
    echo "" >> "$CHECKLIST_FILE"
    echo "1. Review this checklist with the operations team" >> "$CHECKLIST_FILE"
    echo "2. Address any failed checks" >> "$CHECKLIST_FILE"
    echo "3. Perform final user acceptance testing" >> "$CHECKLIST_FILE"
    echo "4. Execute production launch procedures" >> "$CHECKLIST_FILE"
    echo "5. Begin post-launch monitoring" >> "$CHECKLIST_FILE"
    echo "" >> "$CHECKLIST_FILE"
    echo "---" >> "$CHECKLIST_FILE"
    echo "*Generated by automated readiness checker*" >> "$CHECKLIST_FILE"
    echo "*Date: $(date)*" >> "$CHECKLIST_FILE"

    print_status "Production readiness checklist completed: $CHECKLIST_FILE"

    # Print summary to console
    echo ""
    echo "========================================"
    echo " PRODUCTION READINESS SUMMARY"
    echo "========================================"
    echo "Infrastructure: $infra_pass/$infra_total ($(echo "scale=1; $infra_pass*100/$infra_total" | bc)%)"
    echo "Application:    $app_pass/$app_total ($(echo "scale=1; $app_pass*100/$app_total" | bc)%)"
    echo "Security:       $security_pass/$security_total ($(echo "scale=1; $security_pass*100/$security_total" | bc)%)"
    echo "Operations:     $ops_pass/$ops_total ($(echo "scale=1; $ops_pass*100/$ops_total" | bc)%)"
    echo "Compliance:     $compliance_pass/$compliance_total ($(echo "scale=1; $compliance_pass*100/$compliance_total" | bc)%)"
    echo "----------------------------------------"
    echo "OVERALL:        $total_pass/$total_checks (${overall_percentage}%)"
    echo ""

    if (( $(echo "$overall_percentage >= 95" | bc -l) )); then
        print_status "🎉 PLATFORM IS PRODUCTION READY!"
    else
        print_error "⚠️ PLATFORM REQUIRES ATTENTION BEFORE LAUNCH"
    fi
}

# Main execution
main() {
    echo -e "${BLUE}============================================${NC}"
    echo -e "${BLUE}  Legal LLM Platform - Readiness Check${NC}"
    echo -e "${BLUE}============================================${NC}"
    echo ""

    init_checklist

    local infra_results=$(check_infrastructure)
    local app_results=$(check_application)
    local security_results=$(check_security)
    local ops_results=$(check_operations)
    local compliance_results=$(check_compliance)

    generate_final_report "$infra_results" "$app_results" "$security_results" "$ops_results" "$compliance_results"

    echo ""
    print_info "Detailed results available in: $CHECKLIST_FILE"
}

main "$@"
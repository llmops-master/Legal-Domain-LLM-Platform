#!/bin/bash

# Legal LLM Platform Deployment Validation Script
# This script validates that all components are properly deployed and functional

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
NAMESPACE="legal-llm"
API_HOST="api.legal-llm.example.com"
WEB_HOST="app.legal-llm.example.com"

print_header() {
    echo -e "${BLUE}================================${NC}"
    echo -e "${BLUE}  Legal LLM Platform Validation${NC}"
    echo -e "${BLUE}================================${NC}"
    echo ""
}

print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

check_namespace() {
    echo -e "${BLUE}Checking namespace...${NC}"
    if kubectl get namespace "$NAMESPACE" &>/dev/null; then
        print_status "Namespace '$NAMESPACE' exists"
    else
        print_error "Namespace '$NAMESPACE' does not exist"
        return 1
    fi
}

check_pods() {
    echo -e "${BLUE}Checking pod status...${NC}"
    local failed_pods=0

    # Check all deployments
    local deployments=("postgres" "minio" "qdrant" "serving" "web" "prometheus" "grafana" "elasticsearch")
    for deployment in "${deployments[@]}"; do
        local ready_pods=$(kubectl get pods -n "$NAMESPACE" -l "app=$deployment" -o jsonpath='{.items[*].status.conditions[?(@.type=="Ready")].status}' 2>/dev/null | grep -o "True" | wc -l)
        local total_pods=$(kubectl get pods -n "$NAMESPACE" -l "app=$deployment" --no-headers 2>/dev/null | wc -l)

        if [ "$total_pods" -gt 0 ] && [ "$ready_pods" -eq "$total_pods" ]; then
            print_status "$deployment: $ready_pods/$total_pods pods ready"
        else
            print_error "$deployment: $ready_pods/$total_pods pods ready"
            failed_pods=$((failed_pods + 1))
        fi
    done

    return $failed_pods
}

check_services() {
    echo -e "${BLUE}Checking services...${NC}"
    local services=("postgres-service" "minio-service" "qdrant-service" "serving-service" "web-service" "prometheus-service" "grafana-service" "elasticsearch-service")
    local failed_services=0

    for service in "${services[@]}"; do
        if kubectl get service "$service" -n "$NAMESPACE" &>/dev/null; then
            local endpoints=$(kubectl get endpoints "$service" -n "$NAMESPACE" -o jsonpath='{.subsets[*].addresses[*].ip}' 2>/dev/null | wc -w)
            if [ "$endpoints" -gt 0 ]; then
                print_status "$service: $endpoints endpoints available"
            else
                print_warning "$service: no endpoints available"
            fi
        else
            print_error "$service: service not found"
            failed_services=$((failed_services + 1))
        fi
    done

    return $failed_services
}

check_persistence() {
    echo -e "${BLUE}Checking persistent volumes...${NC}"
    local pvcs=("postgres-pvc" "minio-pvc" "qdrant-pvc" "prometheus-pvc" "grafana-pvc" "elasticsearch-pvc")
    local failed_pvcs=0

    for pvc in "${pvcs[@]}"; do
        local status=$(kubectl get pvc "$pvc" -n "$NAMESPACE" -o jsonpath='{.status.phase}' 2>/dev/null)
        if [ "$status" = "Bound" ]; then
            print_status "$pvc: $status"
        else
            print_error "$pvc: $status"
            failed_pvcs=$((failed_pvcs + 1))
        fi
    done

    return $failed_pvcs
}

check_api_health() {
    echo -e "${BLUE}Checking API health...${NC}"
    if curl -k -s "https://$API_HOST/health" | jq -e '.status == "ok"' &>/dev/null; then
        print_status "API health check passed"
        return 0
    else
        print_error "API health check failed"
        return 1
    fi
}

check_web_ui() {
    echo -e "${BLUE}Checking web UI...${NC}"
    local http_code=$(curl -k -s -o /dev/null -w "%{http_code}" "https://$WEB_HOST")
    if [ "$http_code" = "200" ]; then
        print_status "Web UI accessible (HTTP $http_code)"
        return 0
    else
        print_error "Web UI not accessible (HTTP $http_code)"
        return 1
    fi
}

check_monitoring() {
    echo -e "${BLUE}Checking monitoring stack...${NC}"

    # Check Prometheus
    if kubectl exec -n "$NAMESPACE" deployment/prometheus -- wget -q -O - http://localhost:9090/-/healthy &>/dev/null; then
        print_status "Prometheus is healthy"
    else
        print_error "Prometheus health check failed"
    fi

    # Check Grafana
    if kubectl exec -n "$NAMESPACE" deployment/grafana -- wget -q -O - http://localhost:3000/api/health &>/dev/null; then
        print_status "Grafana is healthy"
    else
        print_error "Grafana health check failed"
    fi
}

check_security() {
    echo -e "${BLUE}Checking security configurations...${NC}"

    # Check TLS certificates
    if kubectl get certificate legal-llm-tls -n "$NAMESPACE" &>/dev/null; then
        local status=$(kubectl get certificate legal-llm-tls -n "$NAMESPACE" -o jsonpath='{.status.conditions[0].status}')
        if [ "$status" = "True" ]; then
            print_status "TLS certificate is valid"
        else
            print_error "TLS certificate is not valid"
        fi
    else
        print_warning "TLS certificate not found (cert-manager may not be installed)"
    fi

    # Check network policies
    if kubectl get networkpolicy legal-llm-network-policy -n "$NAMESPACE" &>/dev/null; then
        print_status "Network policies are configured"
    else
        print_warning "Network policies not found"
    fi

    # Check RBAC
    if kubectl get role legal-llm-role -n "$NAMESPACE" &>/dev/null && kubectl get rolebinding legal-llm-rolebinding -n "$NAMESPACE" &>/dev/null; then
        print_status "RBAC is configured"
    else
        print_error "RBAC configuration incomplete"
    fi
}

check_backup() {
    echo -e "${BLUE}Checking backup jobs...${NC}"
    local cronjobs=("postgres-backup" "qdrant-backup")

    for cronjob in "${cronjobs[@]}"; do
        if kubectl get cronjob "$cronjob" -n "$NAMESPACE" &>/dev/null; then
            print_status "$cronjob cronjob exists"
        else
            print_error "$cronjob cronjob not found"
        fi
    done
}

generate_report() {
    echo -e "${BLUE}Generating validation report...${NC}"
    local report_file="deployment_validation_$(date +%Y%m%d_%H%M%S).txt"

    {
        echo "Legal LLM Platform Deployment Validation Report"
        echo "Generated: $(date)"
        echo "Environment: $NAMESPACE"
        echo "==============================================="
        echo ""
        echo "Validation Results:"
        echo "- Namespace: $(kubectl get namespace "$NAMESPACE" &>/dev/null && echo "✓" || echo "✗")"
        echo "- Pods: $(check_pods &>/dev/null && echo "✓" || echo "✗")"
        echo "- Services: $(check_services &>/dev/null && echo "✓" || echo "✗")"
        echo "- Persistence: $(check_persistence &>/dev/null && echo "✓" || echo "✗")"
        echo "- API Health: $(check_api_health &>/dev/null && echo "✓" || echo "✗")"
        echo "- Web UI: $(check_web_ui &>/dev/null && echo "✓" || echo "✗")"
        echo "- Monitoring: $(check_monitoring &>/dev/null && echo "✓" || echo "✗")"
        echo "- Security: $(check_security &>/dev/null && echo "✓" || echo "✗")"
        echo "- Backup: $(check_backup &>/dev/null && echo "✓" || echo "✗")"
        echo ""
        echo "Next Steps:"
        echo "1. Review any failed checks above"
        echo "2. Check pod logs for detailed error messages"
        echo "3. Verify external DNS configuration"
        echo "4. Test end-to-end functionality"
        echo "5. Perform load testing"
    } > "$report_file"

    print_status "Report saved to: $report_file"
}

main() {
    print_header

    local exit_code=0

    check_namespace || exit_code=1
    check_pods || exit_code=1
    check_services || exit_code=1
    check_persistence || exit_code=1
    check_api_health || exit_code=1
    check_web_ui || exit_code=1
    check_monitoring
    check_security
    check_backup

    echo ""
    generate_report

    echo ""
    if [ $exit_code -eq 0 ]; then
        print_status "All critical checks passed! 🎉"
        echo "The Legal LLM Platform is ready for production use."
    else
        print_error "Some checks failed. Please review the issues above."
        echo "Address the failed checks before proceeding to production."
    fi

    return $exit_code
}

main "$@"
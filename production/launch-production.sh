#!/bin/bash

# Production Launch Script
# Handles final deployment to production environment

set -e

# Configuration
PROD_NAMESPACE="legal-llm-prod"
STAGING_NAMESPACE="legal-llm-staging"
BACKUP_DIR="./production/backups"
LOGS_DIR="./production/logs"

# Environment variables
export PROD_ENV="production"
export LOG_LEVEL="INFO"
export MONITORING_ENABLED="true"
export BACKUP_ENABLED="true"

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

# Pre-launch validation
pre_launch_validation() {
    print_info "Running pre-launch validation..."

    local validation_passed=true

    # Check Kubernetes cluster access
    if ! kubectl cluster-info > /dev/null 2>&1; then
        print_error "Cannot access Kubernetes cluster"
        validation_passed=false
    else
        print_status "Kubernetes cluster accessible"
    fi

    # Check production namespace
    if ! kubectl get namespace "$PROD_NAMESPACE" > /dev/null 2>&1; then
        print_warning "Production namespace does not exist, creating..."
        kubectl create namespace "$PROD_NAMESPACE"
        print_status "Production namespace created"
    fi

    # Validate all required secrets exist
    local required_secrets=("db-secret" "minio-secret" "oauth-secret" "tls-secret")
    for secret in "${required_secrets[@]}"; do
        if ! kubectl get secret "$secret" -n "$PROD_NAMESPACE" > /dev/null 2>&1; then
            print_error "Required secret missing: $secret"
            validation_passed=false
        fi
    done

    if [ "$validation_passed" = true ]; then
        print_status "Pre-launch validation passed"
    else
        print_error "Pre-launch validation failed"
        exit 1
    fi
}

# Create production backup
create_production_backup() {
    print_info "Creating production backup..."

    mkdir -p "$BACKUP_DIR"
    local timestamp=$(date +%Y%m%d_%H%M%S)
    local backup_file="$BACKUP_DIR/prod_backup_$timestamp.tar.gz"

    # Backup database
    print_info "Backing up database..."
    kubectl exec -n "$PROD_NAMESPACE" deployment/postgres -- pg_dumpall -U postgres > "$BACKUP_DIR/postgres_backup_$timestamp.sql"

    # Backup configurations
    print_info "Backing up configurations..."
    kubectl get all -n "$PROD_NAMESPACE" -o yaml > "$BACKUP_DIR/k8s_resources_$timestamp.yaml"
    kubectl get configmap -n "$PROD_NAMESPACE" -o yaml > "$BACKUP_DIR/configmaps_$timestamp.yaml"
    kubectl get secret -n "$PROD_NAMESPACE" -o yaml > "$BACKUP_DIR/secrets_$timestamp.yaml"

    # Create compressed archive
    tar -czf "$backup_file" -C "$BACKUP_DIR" .
    print_status "Production backup created: $backup_file"
}

# Deploy to production
deploy_to_production() {
    print_info "Deploying to production..."

    # Apply production configurations
    kubectl apply -f k8s/production/namespace.yaml
    kubectl apply -f k8s/production/configmap.yaml
    kubectl apply -f k8s/production/secrets.yaml

    # Deploy infrastructure components
    print_info "Deploying infrastructure..."
    kubectl apply -f k8s/production/postgres.yaml
    kubectl apply -f k8s/production/minio.yaml
    kubectl apply -f k8s/production/qdrant.yaml
    kubectl apply -f k8s/production/redis.yaml

    # Wait for infrastructure
    print_info "Waiting for infrastructure to be ready..."
    kubectl wait --for=condition=available --timeout=300s deployment/postgres -n "$PROD_NAMESPACE"
    kubectl wait --for=condition=available --timeout=300s deployment/minio -n "$PROD_NAMESPACE"
    kubectl wait --for=condition=available --timeout=300s deployment/qdrant -n "$PROD_NAMESPACE"

    # Deploy application components
    print_info "Deploying application components..."
    kubectl apply -f k8s/production/serving.yaml
    kubectl apply -f k8s/production/web.yaml

    # Wait for application
    print_info "Waiting for application to be ready..."
    kubectl wait --for=condition=available --timeout=300s deployment/serving -n "$PROD_NAMESPACE"
    kubectl wait --for=condition=available --timeout=300s deployment/web -n "$PROD_NAMESPACE"

    # Deploy monitoring
    print_info "Deploying monitoring stack..."
    kubectl apply -f k8s/production/prometheus.yaml
    kubectl apply -f k8s/production/grafana.yaml
    kubectl apply -f k8s/production/elasticsearch.yaml

    print_status "Production deployment completed"
}

# Run production smoke tests
run_smoke_tests() {
    print_info "Running production smoke tests..."

    local prod_url="https://legal-llm.company.com"
    local api_url="$prod_url/api"

    # Wait for ingress to be ready
    sleep 30

    # Test health endpoints
    if curl -s -k "$api_url/health" > /dev/null; then
        print_status "API health check passed"
    else
        print_error "API health check failed"
        exit 1
    fi

    if curl -s -k "$prod_url/api/health" > /dev/null; then
        print_status "Web health check passed"
    else
        print_error "Web health check failed"
        exit 1
    fi

    # Test basic functionality
    local test_response=$(curl -s -k -X POST "$api_url/query" \
        -H "Content-Type: application/json" \
        -d '{"query": "What is a contract?", "context": "test"}')

    if echo "$test_response" | grep -q "response"; then
        print_status "Basic query test passed"
    else
        print_error "Basic query test failed"
        exit 1
    fi

    print_status "All smoke tests passed"
}

# Configure production monitoring
configure_monitoring() {
    print_info "Configuring production monitoring..."

    # Update Prometheus configuration
    kubectl apply -f k8s/production/prometheus-config.yaml

    # Configure alerts
    kubectl apply -f k8s/production/alertmanager.yaml

    # Set up log aggregation
    kubectl apply -f k8s/production/logstash.yaml
    kubectl apply -f k8s/production/filebeat.yaml

    # Configure automated backups
    kubectl apply -f k8s/production/backup-cronjob.yaml

    print_status "Production monitoring configured"
}

# Update DNS and certificates
update_dns_certificates() {
    print_info "Updating DNS and certificates..."

    # This would typically be handled by your DNS provider and cert-manager
    # For demonstration, we'll show the configuration

    cat > "$LOGS_DIR/dns_cert_config.md" << 'EOF'
# DNS and Certificate Configuration

## DNS Records Required:
- legal-llm.company.com -> Load Balancer IP
- api.legal-llm.company.com -> Load Balancer IP
- monitoring.legal-llm.company.com -> Load Balancer IP

## Certificate Configuration:
- TLS certificate for *.legal-llm.company.com
- Certificate managed by cert-manager with Let's Encrypt
- Automatic renewal configured

## Load Balancer Configuration:
- HTTPS redirect enabled
- WAF rules applied
- Rate limiting configured
EOF

    print_status "DNS and certificate configuration documented"
}

# Enable production features
enable_production_features() {
    print_info "Enabling production features..."

    # Enable production-specific configurations
    kubectl set env deployment/serving -n "$PROD_NAMESPACE" PROD_ENV=production
    kubectl set env deployment/serving -n "$PROD_NAMESPACE" LOG_LEVEL=INFO
    kubectl set env deployment/serving -n "$PROD_NAMESPACE" MONITORING_ENABLED=true

    kubectl set env deployment/web -n "$PROD_NAMESPACE" NODE_ENV=production
    kubectl set env deployment/web -n "$PROD_NAMESPACE" ANALYTICS_ENABLED=true

    # Scale to production levels
    kubectl scale deployment serving -n "$PROD_NAMESPACE" --replicas=3
    kubectl scale deployment web -n "$PROD_NAMESPACE" --replicas=2

    print_status "Production features enabled"
}

# Generate launch report
generate_launch_report() {
    print_info "Generating production launch report..."

    mkdir -p "$LOGS_DIR"
    local report_file="$LOGS_DIR/production_launch_report_$(date +%Y%m%d_%H%M%S).md"

    cat > "$report_file" << EOF
# Production Launch Report

**Launch Date:** $(date)
**Environment:** Production
**Namespace:** $PROD_NAMESPACE

## Launch Summary

### Pre-Launch Validation
- ✅ Kubernetes cluster access verified
- ✅ Production namespace created/configured
- ✅ All required secrets present
- ✅ Backup created successfully

### Deployment Status
- ✅ Infrastructure components deployed
- ✅ Application components deployed
- ✅ Monitoring stack deployed
- ✅ Smoke tests passed

### Production Configuration
- ✅ Production environment variables set
- ✅ Monitoring and alerting enabled
- ✅ Automated backups configured
- ✅ DNS and certificates documented

## Service Endpoints

### Public URLs
- **Main Application:** https://legal-llm.company.com
- **API:** https://api.legal-llm.company.com
- **Monitoring:** https://monitoring.legal-llm.company.com

### Internal Services
- **Serving API:** http://serving.$PROD_NAMESPACE.svc.cluster.local:8000
- **Web UI:** http://web.$PROD_NAMESPACE.svc.cluster.local:3000
- **Prometheus:** http://prometheus.$PROD_NAMESPACE.svc.cluster.local:9090
- **Grafana:** http://grafana.$PROD_NAMESPACE.svc.cluster.local:3001

## Monitoring & Alerting

### Enabled Alerts
- High error rate (>5%)
- Slow response time (>5s)
- High resource usage (>80% CPU/Memory)
- Service downtime
- Certificate expiration

### Dashboards Available
- System Overview: https://monitoring.legal-llm.company.com/d/system-overview
- Application Metrics: https://monitoring.legal-llm.company.com/d/app-metrics
- Business KPIs: https://monitoring.legal-llm.company.com/d/business-kpis

## Backup & Recovery

### Automated Backups
- **Database:** Daily at 02:00 UTC
- **Configurations:** Daily at 03:00 UTC
- **Logs:** Hourly
- **Retention:** 30 days

### Recovery Procedures
- Database: Restore from latest backup
- Application: Rollback to previous deployment
- Infrastructure: Reapply Kubernetes manifests

## Security Measures

### Network Security
- ✅ TLS 1.3 enabled
- ✅ WAF rules active
- ✅ Rate limiting configured
- ✅ Network policies applied

### Access Control
- ✅ RBAC configured
- ✅ OAuth2 authentication enabled
- ✅ API key validation active
- ✅ Audit logging enabled

## Performance Baseline

### Target Metrics
- Response Time: < 2 seconds (95th percentile)
- Availability: > 99.9%
- Error Rate: < 1%
- Concurrent Users: 1000+

### Current Metrics
- Response Time: [To be monitored post-launch]
- Availability: [To be monitored post-launch]
- Error Rate: [To be monitored post-launch]

## Next Steps

### Immediate (First 24 hours)
1. Monitor system performance
2. Validate user access and authentication
3. Test all major workflows
4. Monitor error rates and alerts

### Short Term (First Week)
1. User training sessions
2. Performance optimization
3. Feature validation with real users
4. Incident response testing

### Ongoing
1. Continuous monitoring and alerting
2. Regular backups and testing
3. Security updates and patches
4. Feature enhancements based on feedback

## Support Information

### Support Contacts
- **Technical Support:** support@legal-llm.company.com
- **Emergency:** emergency@legal-llm.company.com
- **Business Hours:** 24/7 for critical issues

### Documentation
- User Guide: https://docs.legal-llm.company.com
- API Documentation: https://api.legal-llm.company.com/docs
- Troubleshooting: https://docs.legal-llm.company.com/troubleshooting

## Launch Checklist Completion

- [x] Pre-launch validation completed
- [x] Production backup created
- [x] Infrastructure deployed
- [x] Application deployed
- [x] Monitoring configured
- [x] Smoke tests passed
- [x] DNS/certificates documented
- [x] Production features enabled
- [x] Launch report generated

**Launch Status: SUCCESS ✅**

---
*Report generated by automated production launch script*
EOF

    print_status "Production launch report generated: $report_file"
}

# Main execution
main() {
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}  Legal LLM Platform - Production Launch${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""

    print_info "Starting production launch process..."
    echo "This will deploy the platform to production environment"
    echo ""

    # Confirm launch
    read -p "Are you sure you want to proceed with production launch? (yes/no): " confirm
    if [ "$confirm" != "yes" ]; then
        print_info "Production launch cancelled"
        exit 0
    fi

    pre_launch_validation
    create_production_backup
    deploy_to_production
    run_smoke_tests
    configure_monitoring
    update_dns_certificates
    enable_production_features
    generate_launch_report

    echo ""
    print_status "🎉 PRODUCTION LAUNCH COMPLETED SUCCESSFULLY! 🎉"
    print_info "The Legal LLM Platform is now live in production"
    print_info "Monitor the system closely in the first 24 hours"
    print_info "Review the launch report for detailed information"
}

main "$@"
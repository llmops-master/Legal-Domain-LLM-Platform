# Phase 8: Deployment, Security & Compliance

## Overview
This phase implements production-ready deployment infrastructure with enterprise-grade security, compliance, and disaster recovery capabilities for the Legal LLM Platform.

## Infrastructure Components

### Kubernetes Cluster Setup
- **Multi-zone cluster** with GPU nodes for model serving
- **Node groups**: CPU-optimized, GPU-accelerated, storage-optimized
- **Auto-scaling** based on CPU/memory utilization
- **Network policies** for microsegmentation

### Storage & Persistence
- **Persistent Volumes**: SSD-backed storage for databases
- **Backup storage**: Object storage for long-term retention
- **Cross-region replication**: Disaster recovery data sync

### Security Implementation
- **TLS 1.3 encryption** for all external communications
- **RBAC policies** with least-privilege access
- **Network policies** restricting pod-to-pod communication
- **Pod Security Policies** preventing privilege escalation

## Deployment Options

### Option 1: Kubernetes Manifests
```bash
# Deploy using raw manifests
kubectl apply -f k8s/base/
kubectl apply -f k8s/components/
kubectl apply -f k8s/security/
kubectl apply -f k8s/backup/
```

### Option 2: Helm Chart
```bash
# Add Helm repository
helm repo add legal-llm https://charts.legal-llm.com
helm repo update

# Install with custom values
helm install legal-llm legal-llm/legal-llm \
  --namespace legal-llm \
  --create-namespace \
  --values values-production.yaml
```

### Option 3: GitOps (ArgoCD)
```yaml
# argocd-application.yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: legal-llm
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/your-org/legal-llm-platform
    path: k8s
    targetRevision: HEAD
  destination:
    server: https://kubernetes.default.svc
    namespace: legal-llm
```

## Environment Configurations

### Development Environment
```yaml
# Minimal setup for development
postgresql:
  persistence:
    size: 10Gi
minio:
  persistence:
    size: 50Gi
serving:
  replicaCount: 1
  resources:
    requests:
      nvidia.com/gpu: 0  # CPU-only for dev
```

### Staging Environment
```yaml
# Pre-production testing
serving:
  replicaCount: 2
  autoscaling:
    enabled: true
monitoring:
  enabled: true
backup:
  enabled: true
```

### Production Environment
```yaml
# Full production setup
serving:
  replicaCount: 3
  autoscaling:
    enabled: true
    maxReplicas: 10
monitoring:
  enabled: true
  elasticsearch:
    enabled: true
backup:
  enabled: true
security:
  networkPolicy:
    enabled: true
  podSecurityPolicy:
    enabled: true
ingress:
  enabled: true
  hosts:
    - host: api.legal-llm.yourcompany.com
    - host: app.legal-llm.yourcompany.com
```

## Security Configuration

### Certificate Management
```bash
# Install cert-manager
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.12.0/cert-manager.yaml

# Create Let's Encrypt issuer
kubectl apply -f k8s/security/cert-issuer.yaml

# Certificates will be automatically provisioned
kubectl get certificates
```

### Secret Management
```bash
# Create secrets (replace with actual values)
kubectl create secret generic legal-llm-secrets \
  --from-literal=postgres-password='your-secure-password' \
  --from-literal=jwt-secret='your-jwt-secret' \
  --from-literal=minio-access-key='your-minio-key' \
  --from-literal=minio-secret-key='your-minio-secret' \
  --from-file=tls.crt=path/to/cert \
  --from-file=tls.key=path/to/key
```

### Network Security
```bash
# Apply network policies
kubectl apply -f k8s/security/network-policy.yaml

# Verify policies
kubectl get networkpolicies
```

## Monitoring Setup

### Prometheus & Grafana
```bash
# Access Grafana
kubectl port-forward svc/grafana-service 3000:3000 -n legal-llm

# Default credentials: admin/admin
# Import dashboard from monitoring/grafana-dashboard.json
```

### AlertManager
```bash
# Configure alert routing
kubectl apply -f monitoring/alertmanager.yml

# Test alerts
kubectl port-forward svc/alertmanager 9093:9093 -n legal-llm
```

## Backup & Recovery

### Automated Backups
```bash
# View backup jobs
kubectl get cronjobs -n legal-llm

# Manual backup trigger
kubectl create job manual-postgres-backup --from=cronjob/postgres-backup -n legal-llm
```

### Disaster Recovery Testing
```bash
# Simulate node failure
kubectl drain node-name --ignore-daemonsets

# Test recovery
kubectl get pods -n legal-llm --watch

# Restore from backup
kubectl apply -f backup/restore-job.yaml
```

## Compliance Validation

### Security Scanning
```bash
# Run vulnerability scan
chmod +x security/vulnerability-scan.sh
./security/vulnerability-scan.sh
```

### Compliance Checklist
- [ ] Review `security/compliance-checklist.md`
- [ ] Complete GDPR/HIPAA/SOC 2 requirements
- [ ] Document security controls
- [ ] Perform penetration testing

## Performance Optimization

### GPU Resource Management
```yaml
# GPU scheduling
nodeSelector:
  accelerator: nvidia-tesla-v100
tolerations:
- key: "nvidia.com/gpu"
  operator: "Exists"
  effect: "NoSchedule"
resources:
  limits:
    nvidia.com/gpu: 1
```

### Horizontal Pod Autoscaling
```yaml
# CPU-based scaling
metrics:
- type: Resource
  resource:
    name: cpu
    target:
      type: Utilization
      averageUtilization: 70
```

## Troubleshooting

### Common Issues

#### Pod Startup Failures
```bash
# Check pod status
kubectl describe pod pod-name -n legal-llm

# Check logs
kubectl logs pod-name -n legal-llm

# Check events
kubectl get events -n legal-llm --sort-by=.metadata.creationTimestamp
```

#### Database Connection Issues
```bash
# Test database connectivity
kubectl exec -it postgres-pod -n legal-llm -- psql -U legal_user -d legal_llm

# Check service endpoints
kubectl get endpoints -n legal-llm
```

#### GPU Allocation Problems
```bash
# Check GPU resources
kubectl describe nodes | grep -A 10 "Allocated resources"

# Check GPU operator status
kubectl get pods -n gpu-operator
```

## Maintenance Procedures

### Rolling Updates
```bash
# Update serving deployment
kubectl set image deployment/serving serving=new-image:tag -n legal-llm

# Monitor rollout
kubectl rollout status deployment/serving -n legal-llm
```

### Cluster Upgrades
```bash
# Upgrade control plane
eksctl upgrade cluster --name=legal-llm-cluster

# Upgrade node groups
eksctl upgrade nodegroup --cluster=legal-llm-cluster --name=gpu-nodes
```

### Certificate Renewal
```bash
# Check certificate status
kubectl get certificates -n legal-llm

# Renew if needed
kubectl delete certificate legal-llm-tls -n legal-llm
kubectl apply -f k8s/security/cert-issuer.yaml
```

## Cost Optimization

### Resource Rightsizing
```bash
# Monitor resource usage
kubectl top pods -n legal-llm

# Adjust resource requests/limits
kubectl edit deployment serving -n legal-llm
```

### Auto-scaling Configuration
```yaml
# Scale down during off-hours
behavior:
  scaleDown:
    stabilizationWindowSeconds: 300
    policies:
    - type: Percent
      value: 50
      periodSeconds: 60
```

## Milestones Achieved
- ✅ Kubernetes manifests created with GPU support
- ✅ Helm chart for automated deployment
- ✅ RBAC and network policies implemented
- ✅ TLS encryption configured
- ✅ Backup and disaster recovery procedures
- ✅ Security scanning and compliance checklists
- ✅ Monitoring and alerting setup
- ✅ Multi-environment configurations

## Next Steps
1. **Infrastructure Provisioning**: Set up cloud resources (EKS/GKE/AKS)
2. **CI/CD Pipeline**: Implement automated deployment
3. **Load Testing**: Validate performance under load
4. **Production Go-live**: Execute deployment plan
5. **Post-deployment Monitoring**: Establish SRE practices
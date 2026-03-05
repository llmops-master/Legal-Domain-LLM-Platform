# Legal Domain LLM Platform - Phase 9: Pilot Testing

This directory contains the complete pilot testing infrastructure for validating the Legal LLM Platform before production deployment.

## Overview

Phase 9 focuses on comprehensive pilot testing with real users to validate functionality, collect feedback, and enable continuous improvement through incremental retraining.

## Scripts Overview

### Core Pilot Scripts

#### `load-pilot-data.sh`
Loads sample legal documents into the platform for testing.
- **Purpose**: Populate the system with test data
- **Usage**: `./load-pilot-data.sh`
- **What it does**:
  - Validates API connectivity
  - Uploads sample legal documents (contracts, case law, regulations)
  - Processes documents through the data pipeline
  - Verifies embeddings and vector storage

#### `run-pilot-tests.sh`
Executes automated test queries against the platform.
- **Purpose**: Validate system functionality and performance
- **Usage**: `./run-pilot-tests.sh`
- **What it does**:
  - Runs predefined legal queries
  - Measures response times and accuracy
  - Tests different query categories (contracts, case law, regulatory)
  - Generates performance metrics and test reports

#### `collect-feedback.sh`
Collects and analyzes user feedback from the platform.
- **Purpose**: Gather quality metrics and improvement data
- **Usage**: `./collect-feedback.sh`
- **What it does**:
  - Retrieves feedback from the web UI
  - Analyzes ratings and hallucination flags
  - Identifies patterns in user corrections
  - Triggers retraining when quality thresholds are met

#### `trigger-retraining.sh`
Performs incremental model retraining based on collected feedback.
- **Purpose**: Continuously improve model quality
- **Usage**: `./trigger-retraining.sh`
- **What it does**:
  - Converts feedback into training data
  - Runs lightweight fine-tuning
  - Registers new model version
  - Deploys updated model to production

### Orchestration Scripts

#### `run-pilot-cycle.sh`
Complete automated pilot testing cycle.
- **Purpose**: End-to-end pilot validation
- **Usage**: `./run-pilot-cycle.sh`
- **What it does**:
  - Loads pilot data
  - Runs automated tests
  - Collects simulated feedback
  - Triggers retraining if needed
  - Generates comprehensive pilot report

#### `monitor-pilot.sh`
Monitors system performance during pilot testing.
- **Purpose**: Track system health and performance
- **Usage**:
  - Single run: `./monitor-pilot.sh single`
  - Continuous: `./monitor-pilot.sh continuous [duration_minutes]`
- **What it does**:
  - Collects system and application metrics
  - Analyzes for performance issues
  - Generates monitoring reports
  - Integrates with Prometheus/Grafana

#### `validate-pilot.sh`
Comprehensive pre-pilot validation suite.
- **Purpose**: Ensure system readiness for production pilot
- **Usage**: `./validate-pilot.sh`
- **What it does**:
  - Validates all system components
  - Tests API endpoints
  - Benchmarks performance
  - Runs security validation
  - Generates readiness assessment report

## Directory Structure

```
pilot/
├── load-pilot-data.sh          # Data loading script
├── run-pilot-tests.sh          # Automated testing
├── collect-feedback.sh         # Feedback collection
├── trigger-retraining.sh       # Incremental retraining
├── run-pilot-cycle.sh          # Complete pilot cycle
├── monitor-pilot.sh            # System monitoring
├── validate-pilot.sh           # Pre-pilot validation
├── results/                    # Generated reports and data
│   ├── test_results_*.json
│   ├── feedback_*.json
│   ├── pilot_report_*.md
│   ├── monitoring_report_*.md
│   └── validation_report_*.md
├── feedback/                   # Collected feedback data
│   ├── feedback_*.json
│   └── retraining_trigger_*.json
├── monitoring/                 # Performance metrics
│   └── metrics_*.json
├── validation/                 # Validation test results
│   ├── api_tests_*.json
│   ├── pipeline_test_*.json
│   ├── benchmark_*.json
│   └── security_check_*.json
└── retraining_data/            # Prepared training data
    └── retraining_data_*.jsonl
```

## Pilot Testing Workflow

### Phase 9.1: Pre-Pilot Validation
```bash
# 1. Validate system readiness
./validate-pilot.sh

# 2. Review validation report
cat results/validation_report_*.md
```

### Phase 9.2: Initial Pilot Setup
```bash
# 1. Load pilot data
./load-pilot-data.sh

# 2. Run automated tests
./run-pilot-tests.sh

# 3. Start monitoring
./monitor-pilot.sh continuous 120  # Monitor for 2 hours
```

### Phase 9.3: User Pilot Testing
```bash
# 1. Deploy to pilot users
# (System is now ready for real user testing)

# 2. Collect feedback during pilot
./collect-feedback.sh

# 3. Monitor system during user testing
./monitor-pilot.sh continuous 480  # Monitor for 8 hours
```

### Phase 9.4: Feedback Analysis & Improvement
```bash
# 1. Analyze collected feedback
./collect-feedback.sh

# 2. Trigger retraining if needed
./trigger-retraining.sh

# 3. Run full cycle validation
./run-pilot-cycle.sh
```

### Phase 9.5: Pilot Completion
```bash
# 1. Generate final pilot report
./run-pilot-cycle.sh

# 2. Review all results
ls -la results/
cat results/pilot_report_*.md
```

## Key Metrics & Success Criteria

### Performance Targets
- **Response Time**: < 3 seconds average
- **Success Rate**: > 95% of queries
- **CPU Usage**: < 80% sustained
- **Memory Usage**: < 85% sustained

### Quality Targets
- **User Rating**: > 0.75 average
- **Hallucination Rate**: < 5%
- **Feedback Volume**: > 10 items for retraining

### System Availability
- **Uptime**: > 99.5% during pilot
- **Error Rate**: < 2% of requests
- **Data Pipeline**: 100% success rate

## Configuration

### Environment Variables
```bash
# API Endpoints
SERVING_URL=http://localhost:8000
WEB_URL=http://localhost:3000
PROMETHEUS_URL=http://localhost:9090
GRAFANA_URL=http://localhost:3001

# Data Directories
PILOT_DIR=./pilot
RESULTS_DIR=./pilot/results
FEEDBACK_DIR=./pilot/feedback

# Model Settings
MLFLOW_URI=http://localhost:5000
```

### Retraining Thresholds
- **Rating Threshold**: < 0.7 triggers retraining
- **Hallucination Rate**: > 5% triggers retraining
- **Minimum Feedback**: 10 items required
- **Training Epochs**: 2 (incremental)
- **Learning Rate**: 1e-5

## Troubleshooting

### Common Issues

#### Scripts Fail to Execute
```bash
# Ensure execute permissions
chmod +x pilot/*.sh

# Check dependencies
python3 -c "import requests, psutil, jq"  # For monitoring/validation
```

#### API Connection Issues
```bash
# Check if services are running
curl http://localhost:8000/health
curl http://localhost:3000/api/health

# Verify network connectivity
telnet localhost 8000
```

#### Data Loading Failures
```bash
# Check storage connectivity
python3 -c "from storage.minio_interface import MinIOInterface; MinIOInterface().test_connection()"

# Verify vector database
python3 -c "from vector_db.qdrant_client import QdrantClient; QdrantClient().health_check()"
```

#### Retraining Issues
```bash
# Check MLflow connectivity
curl http://localhost:5000/health

# Verify model registry
python3 -c "from ml.model_registry import ModelRegistry; ModelRegistry().list_models()"
```

### Log Locations
- **Application Logs**: `logs/` directory
- **Pilot Results**: `pilot/results/` directory
- **Monitoring Data**: `pilot/monitoring/` directory
- **Validation Results**: `pilot/validation/` directory

## Integration Points

### External Systems
- **Prometheus**: Metrics collection at `http://localhost:9090`
- **Grafana**: Dashboards at `http://localhost:3001`
- **MLflow**: Model tracking at `http://localhost:5000`
- **Web UI**: User interface at `http://localhost:3000`

### Data Sources
- **PostgreSQL**: Metadata and feedback storage
- **MinIO**: Document storage
- **Qdrant**: Vector embeddings
- **Elasticsearch**: Log aggregation (optional)

## Security Considerations

### Data Privacy
- All pilot data is anonymized
- Feedback collection includes PII redaction
- Logs exclude sensitive information
- Test queries use synthetic legal content

### Access Control
- Pilot scripts require appropriate permissions
- API endpoints validate authentication
- Model artifacts are version controlled
- Audit logs track all operations

## Next Steps After Pilot

### Phase 9 Completion Criteria
- [ ] All validation checks pass
- [ ] Pilot users successfully interact with system
- [ ] Feedback collection pipeline operational
- [ ] Incremental retraining triggered and successful
- [ ] Performance metrics meet targets
- [ ] System stability demonstrated

### Production Deployment Preparation
1. **Scale Testing**: Validate under production loads
2. **Security Audit**: Complete penetration testing
3. **Compliance Review**: Final legal and regulatory approval
4. **User Training**: Prepare end-user documentation
5. **Operations Handbook**: Create runbooks and procedures

### Continuous Improvement
1. **Feedback Loop**: Maintain ongoing feedback collection
2. **Model Updates**: Regular incremental retraining
3. **Performance Monitoring**: Continuous system optimization
4. **Feature Enhancement**: User-driven feature development

---

## Quick Start

For a complete pilot testing cycle:

```bash
# 1. Validate system
./validate-pilot.sh

# 2. Run automated pilot
./run-pilot-cycle.sh

# 3. Monitor during testing
./monitor-pilot.sh continuous 60

# 4. Review results
ls results/*.md
```

This completes Phase 9 implementation with comprehensive pilot testing infrastructure! 🎉
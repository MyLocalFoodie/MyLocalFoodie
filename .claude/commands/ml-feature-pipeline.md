---
description: End-to-end ML feature development from data pipeline through model deployment and monitoring
tags: [machine-learning, mlops, data-pipeline, model-training, deployment, autonomous]
---

# ML Feature Pipeline - Complete Machine Learning Feature Development

Execute comprehensive ML feature development from data engineering through production deployment with autonomous multi-agent orchestration.

## Phase 1: Requirements & Data Analysis

**Initial Setup:**
1. Load project context from `.claude/context/`
2. Define ML problem (classification, regression, ranking, etc.)
3. Establish success metrics and evaluation criteria
4. Identify data sources and availability
5. Define model performance requirements

## Phase 2: Data Engineering & Pipeline Development

**Sequential Agent Execution:**

### Data Discovery & Assessment
**Agent:** `data-scientist` (Opus)
**Tasks:**
- Identify available data sources
- Assess data quality and completeness
- Analyze data volume and velocity
- Identify data gaps and limitations
- Document data schemas and formats
- Analyze data distribution and statistics
- Identify potential data quality issues
- Define data requirements for model training

### Data Pipeline Architecture
**Agent:** `data-engineer` (Sonnet)
**Skills:** N/A
**Tasks:**
- Design ETL/ELT pipeline architecture
- Select data processing framework (Spark, Dask, Pandas)
- Design data storage strategy (data lake, warehouse)
- Plan batch vs streaming processing
- Design data validation and quality checks
- Plan data versioning strategy
- Design pipeline orchestration (Airflow, Prefect)
- Document data lineage and provenance

### Data Pipeline Implementation
**Agent:** `data-engineer` (Sonnet)
**Skills:** N/A
**Tasks:**
- Implement data ingestion from sources
- Build data transformation pipelines
- Implement data validation and quality checks
- Add data cleaning and preprocessing
- Implement feature extraction pipelines
- Add data versioning and snapshotting
- Implement pipeline monitoring and logging
- Add error handling and retry logic
- Create pipeline tests

## Phase 3: Feature Engineering

**Agent:** `ml-engineer` (Opus)
**Skills:** `ml-pipeline-workflow`
**Tasks:**
- Analyze feature importance and relevance
- Design feature transformations
- Implement feature engineering pipeline
- Handle missing values and outliers
- Encode categorical variables
- Scale/normalize numerical features
- Create derived features
- Implement feature selection
- Handle feature leakage prevention
- Create feature documentation
- Implement feature store (if applicable)

## Phase 4: Model Development & Training

**Parallel Agent Execution:**

### Model Design & Selection
**Agent:** `ml-engineer` (Opus)
**Skills:** `ml-pipeline-workflow`
**Tasks:**
- Select candidate algorithms
- Design model architecture
- Define hyperparameter search space
- Plan model evaluation strategy
- Design cross-validation approach
- Define baseline model
- Document model selection rationale

### Experiment Setup & Tracking
**Agent:** `mlops-engineer` (Opus)
**Tasks:**
- Set up experiment tracking (MLflow, W&B, Neptune)
- Configure model registry
- Design experiment naming convention
- Set up hyperparameter optimization (Optuna, Ray Tune)
- Configure compute resources
- Set up distributed training (if needed)
- Configure experiment logging
- Set up artifact storage

### Model Training Implementation
**Agent:** `ml-engineer` (Opus)
**Skills:** `ml-pipeline-workflow`
**Tasks:**
- Implement training pipeline
- Add data loading and batching
- Implement model training loop
- Add validation during training
- Implement early stopping
- Add gradient clipping/regularization
- Implement checkpoint saving
- Add training progress logging
- Implement hyperparameter tuning
- Add distributed training (if applicable)
- Create training visualization

### Model Evaluation
**Agent:** `ml-engineer` (Opus)
**Tasks:**
- Define evaluation metrics (accuracy, precision, recall, F1, AUC, RMSE, etc.)
- Implement evaluation pipeline
- Evaluate on validation set
- Perform cross-validation
- Analyze model errors and failure modes
- Check for overfitting/underfitting
- Evaluate fairness and bias
- Perform ablation studies
- Generate evaluation reports
- Compare with baseline models

## Phase 5: Model Optimization

**Agent:** `ml-engineer` (Opus)
**Skills:** `ml-pipeline-workflow`
**Tasks:**
- Hyperparameter optimization
- Feature selection optimization
- Model architecture tuning
- Ensemble methods exploration
- Model compression (if needed)
- Quantization for inference (if applicable)
- Pruning (if applicable)
- Knowledge distillation (if applicable)
- A/B test design for multiple models

## Phase 6: Model Validation & Testing

**Parallel Agent Execution:**

### Model Testing
**Agent:** `test-automator` (Sonnet)
**Skills:** `python-testing-patterns`
**Tasks:**
- Implement unit tests for data processing
- Add tests for feature engineering
- Create tests for model inference
- Implement integration tests for pipeline
- Add regression tests for model performance
- Create tests for edge cases
- Implement data drift detection tests
- Add model bias and fairness tests

### Model Validation
**Agent:** `ml-engineer` (Opus)
**Tasks:**
- Validate on held-out test set
- Perform temporal validation (if time-series)
- Test on out-of-distribution data
- Validate model assumptions
- Check model calibration
- Perform sensitivity analysis
- Validate input/output schemas
- Check prediction latency requirements
- Validate memory requirements

## Phase 7: Model Deployment Infrastructure

**Parallel Agent Execution:**

### Model Serving Setup
**Agent:** `mlops-engineer` (Opus)
**Skills:** N/A
**Tasks:**
- Select serving framework (TensorFlow Serving, TorchServe, FastAPI, BentoML)
- Implement model API endpoints
- Add request/response validation
- Implement batch prediction (if needed)
- Add model caching (if applicable)
- Implement model versioning in serving
- Add A/B testing framework
- Configure autoscaling
- Add request logging

### Deployment Pipeline
**Agent:** `deployment-engineer` (Sonnet)
**Skills:** `deployment-pipeline-design`, `github-actions-templates`
**Tasks:**
- Create model containerization (Docker)
- Set up model deployment pipeline
- Configure staging environment
- Implement canary deployment
- Add blue-green deployment (if applicable)
- Configure rollback mechanism
- Add deployment health checks
- Create deployment documentation

## Phase 8: Model Monitoring & Observability

**Agent:** `observability-engineer` (Opus)
**Skills:** `prometheus-configuration`, `grafana-dashboards`, `slo-implementation`
**Tasks:**
- **Prediction Monitoring**
  - Track prediction latency
  - Monitor prediction throughput
  - Log prediction inputs/outputs (sampled)
  - Track prediction confidence scores
  - Monitor error rates

- **Model Performance Monitoring**
  - Track online metrics (if labels available)
  - Implement model performance dashboards
  - Set up automated retraining triggers
  - Monitor model degradation
  - Track A/B test results

- **Data Monitoring**
  - Implement feature drift detection
  - Monitor data quality in production
  - Track data distribution shifts
  - Detect anomalies in input data
  - Monitor missing value patterns

- **Infrastructure Monitoring**
  - Monitor model serving resource usage
  - Track API response times
  - Monitor cache hit rates
  - Track batch processing performance
  - Monitor data pipeline health

- **Alerting Setup**
  - Model performance degradation alerts
  - Data drift alerts
  - Prediction latency alerts
  - Error rate alerts
  - Data quality alerts

## Phase 9: ML Infrastructure & MLOps

**Agent:** `mlops-engineer` (Opus)
**Tasks:**
- Set up automated retraining pipeline
- Configure model versioning and registry
- Implement model lineage tracking
- Set up feature store (if applicable)
- Configure experiment tracking
- Implement automated model evaluation
- Add model rollback automation
- Configure model governance
- Implement model explainability tools
- Set up model audit logging

## Phase 10: Documentation & Knowledge Transfer

**Agent:** `docs-architect` (Opus)
**Tasks:**
- Document model architecture and design
- Create model card (description, use cases, limitations)
- Document data requirements and sources
- Create feature engineering documentation
- Document training procedures
- Write model API documentation
- Create monitoring playbook
- Document retraining procedures
- Write troubleshooting guide
- Create handover documentation for stakeholders

## Phase 11: Production Validation

**Sequential Validation:**

1. **Shadow Mode Testing**
   - Run predictions alongside existing system
   - Compare outputs without impacting users
   - Validate prediction quality
   - Monitor performance metrics

2. **Canary Deployment**
   - Deploy to small percentage of traffic
   - Monitor prediction quality
   - Compare with baseline
   - Gradually increase traffic

3. **A/B Testing**
   - Run controlled experiment
   - Measure business metrics
   - Compare model variants
   - Statistical significance testing

4. **Full Production Rollout**
   - Deploy to 100% traffic
   - Monitor closely for issues
   - Validate business metrics
   - Document lessons learned

## Execution Protocol

**Token Budget Management:**
- Use `.venv` for all Python ML operations
- Respect ignored directories
- Focus on relevant data subsets for analysis
- Use efficient data sampling for exploration
- Maintain context efficiency per CLAUDE.md

**Autonomy Requirements:**
- Agents autonomously design and implement pipelines
- Automated model selection and hyperparameter tuning
- Self-directed monitoring setup
- Autonomous quality validation
- Human intervention for business metric definitions and deployment decisions

**Quality Gates:**
- Model performance meets defined thresholds
- Data pipeline tests passing
- Model tests passing
- Monitoring operational before deployment
- Documentation complete

**Safety Protocols:**
- Shadow mode before canary deployment
- Canary before full rollout
- Automated rollback on performance degradation
- Data quality validation before training
- Model validation before deployment

## Deliverables

**Mandatory Outputs:**

1. **ML Project Report** (Single consolidated file)
   - Location: `.claude/summaries/`
   - Naming: `YYYY-MM-DD_HH-MM_session-NNN.md`
   - Contents:
     - Problem definition and requirements
     - Data analysis and insights
     - Feature engineering approach
     - Model architecture and selection
     - Training results and evaluation
     - Hyperparameter tuning results
     - Deployment strategy and results
     - Monitoring setup details
     - Known limitations and future improvements

2. **Code Artifacts**
   - Data pipeline implementation
   - Feature engineering code
   - Model training scripts
   - Model serving API
   - Tests (data, model, integration)
   - Deployment configurations

3. **Model Artifacts**
   - Trained model files
   - Model metadata and configuration
   - Feature importance analysis
   - Evaluation metrics and reports
   - Model card documentation

4. **MLOps Infrastructure**
   - Experiment tracking setup
   - Model registry configuration
   - Monitoring dashboards
   - Alert configurations
   - Retraining pipeline

5. **Context Updates** (Mandatory per CLAUDE.md)
   - Update project-context.md and project-context.json
   - Save session-context to `.claude/context/sessions/completed/`

## Success Criteria

**ML feature is complete when:**
- ✓ Data pipeline operational and tested
- ✓ Model meets performance requirements
- ✓ Model deployed to production
- ✓ Monitoring and alerting operational
- ✓ A/B testing showing positive results
- ✓ Data quality checks in place
- ✓ Model drift detection configured
- ✓ Automated retraining pipeline ready
- ✓ Documentation complete
- ✓ Context saved per CLAUDE.md

## Usage Examples

```bash
# Basic invocation
/ml-feature-pipeline

# With specific ML task
/ml-feature-pipeline "Customer churn prediction model"

# With specific requirement
/ml-feature-pipeline --task classification --metric "F1 > 0.85"

# Natural language alternative
"Build customer churn prediction model with production deployment"
```

## Model Orchestration Pattern

```
Phase 1-2 (Requirements & Data): Opus (data-scientist, data-engineer: Sonnet)
Phase 3-5 (Feature Eng & Training): Opus (ml-engineer, mlops-engineer)
Phase 6 (Testing): Sonnet (test-automator) + Opus (ml-engineer)
Phase 7 (Deployment): Opus (mlops-engineer) + Sonnet (deployment-engineer)
Phase 8-9 (Monitoring & MLOps): Opus (observability-engineer, mlops-engineer)
Phase 10 (Documentation): Opus (docs-architect)
```

**Rationale:** ML development requires deep reasoning and expertise (Opus), while automation and testing can leverage Sonnet for efficiency.

---

**Invocation:** `/ml-feature-pipeline [description] [--task TYPE] [--metric REQUIREMENT]`

**Estimated Completion:** 60-120 minutes depending on ML complexity

**Token Budget:** Optimized with data sampling and targeted analysis

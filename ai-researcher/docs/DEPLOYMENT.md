# Deployment Guide - AWS and Azure

## Table of Contents

1. [AWS Deployment](#aws-deployment)
2. [Azure Deployment](#azure-deployment)
3. [Kubernetes Deployment](#kubernetes-deployment)
4. [Security Considerations](#security-considerations)

## AWS Deployment

### Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                       AWS Account                            │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐   │
│  │         Application Load Balancer (ALB)              │   │
│  │              (Port 80, 443)                          │   │
│  └────┬──────────────────────────────────────────────────┘  │
│       │                                                      │
│  ┌────▼──────────────────────────────────────────────────┐  │
│  │    ECS Fargate Cluster - AI Research API              │  │
│  │    ├─ Task 1 (2 vCPU, 4GB RAM)                       │  │
│  │    ├─ Task 2 (2 vCPU, 4GB RAM)                       │  │
│  │    └─ Auto Scaling Group (2-10 tasks)                │  │
│  └────┬──────────────────────────────────────────────────┘  │
│       │                                                      │
│  ┌────▼────────────────────────────────────────────────┐    │
│  │  VPC with Public & Private Subnets                  │    │
│  │                                                     │    │
│  │  ┌──────────────┐  ┌──────────────┐                │    │
│  │  │ RDS Aurora   │  │ ElastiCache  │                │    │
│  │  │ PostgreSQL   │  │ Redis        │                │    │
│  │  └──────────────┘  └──────────────┘                │    │
│  │                                                     │    │
│  │  ┌──────────────┐  ┌──────────────┐                │    │
│  │  │ DocumentDB   │  │ Pinecone/    │                │    │
│  │  │ (MongoDB)    │  │ OpenSearch   │                │    │
│  │  └──────────────┘  └──────────────┘                │    │
│  │                                                     │    │
│  │  ┌──────────────────────────────────┐              │    │
│  │  │ S3 Buckets                       │              │    │
│  │  │ ├─ Paper Storage                 │              │    │
│  │  │ ├─ Report Output                 │              │    │
│  │  │ └─ Logs & Backups                │              │    │
│  │  └──────────────────────────────────┘              │    │
│  │                                                     │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐   │
│  │    CloudWatch Logs, Metrics & Alarms                │   │
│  │    CloudTrail for Audit Logging                     │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

### Deployment Steps

#### 1. Create Infrastructure with Terraform

```bash
cd infrastructure/terraform
terraform init
terraform plan -var-file=aws.tfvars
terraform apply -var-file=aws.tfvars
```

#### 2. ECR Repository Setup

```bash
aws ecr create-repository --repository-name ai-research-platform --region us-east-1

aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin {ACCOUNT_ID}.dkr.ecr.us-east-1.amazonaws.com

docker build -t ai-research-platform:latest -f infrastructure/docker/Dockerfile .
docker tag ai-research-platform:latest {ACCOUNT_ID}.dkr.ecr.us-east-1.amazonaws.com/ai-research-platform:latest
docker push {ACCOUNT_ID}.dkr.ecr.us-east-1.amazonaws.com/ai-research-platform:latest
```

#### 3. RDS Database Setup

```bash
# Create RDS Aurora PostgreSQL cluster
aws rds create-db-cluster \
  --db-cluster-identifier ai-research-cluster \
  --engine aurora-postgresql \
  --master-username postgres \
  --master-user-password {STRONG_PASSWORD} \
  --database-name ai_research \
  --db-subnet-group-name ai-research-subnet-group
```

#### 4. ECS Task Definition

```json
{
  "family": "ai-research-api",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "2048",
  "memory": "4096",
  "containerDefinitions": [
    {
      "name": "api",
      "image": "{ACCOUNT_ID}.dkr.ecr.us-east-1.amazonaws.com/ai-research-platform:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "DATABASE_URL",
          "value": "postgresql://postgres:{PASSWORD}@ai-research-cluster.cluster-{REGION}.rds.amazonaws.com:5432/ai_research"
        },
        {
          "name": "GOOGLE_API_KEY",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:123456789012:secret:google-api-key"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/ai-research-api",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      },
      "healthCheck": {
        "command": [
          "CMD-SHELL",
          "curl -f http://localhost:8000/health || exit 1"
        ],
        "interval": 30,
        "timeout": 5,
        "retries": 3,
        "startPeriod": 60
      }
    }
  ]
}
```

#### 5. Deploy ECS Service

```bash
aws ecs create-service \
  --cluster ai-research-cluster \
  --service-name ai-research-api \
  --task-definition ai-research-api:1 \
  --desired-count 2 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx],assignPublicIp=DISABLED}" \
  --load-balancers targetGroupArn=arn:aws:elasticloadbalancing:us-east-1:123456789012:targetgroup/ai-research/xxx,containerName=api,containerPort=8000
```

### AWS Cost Optimization

- **ECS Fargate**: ~$0.05-0.10 per hour per task
- **RDS Aurora**: ~$0.10-0.20 per hour
- **ElastiCache Redis**: ~$0.02-0.05 per hour
- **S3**: ~$0.023 per GB stored
- **Data Transfer**: First 1GB/month free, then ~$0.09/GB

**Estimated Monthly Cost**: $300-500 (2-task setup with database)

## Azure Deployment

### Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│               Azure Resource Group                       │
│                                                          │
│  ┌──────────────────────────────────────────────────┐  │
│  │    Application Gateway (Ingress)                  │  │
│  └────┬─────────────────────────────────────────────┘  │
│       │                                                 │
│  ┌────▼──────────────────────────────────────────────┐ │
│  │  Azure Kubernetes Service (AKS)                   │ │
│  │  ├─ Node Pool 1: 2-10 nodes                       │ │
│  │  ├─ Pod: AI Research API (replicas: 2-10)        │ │
│  │  └─ Horizontal Pod Autoscaler                     │ │
│  └────┬──────────────────────────────────────────────┘ │
│       │                                                 │
│  ┌────▼──────────────────────────────────────────────┐ │
│  │  Azure Virtual Network (VNET)                      │ │
│  │                                                     │ │
│  │  ┌──────────────┐  ┌──────────────┐               │ │
│  │  │ Azure SQL DB │  │ Azure Cache  │               │ │
│  │  │ PostgreSQL   │  │ for Redis    │               │ │
│  │  └──────────────┘  └──────────────┘               │ │
│  │                                                     │ │
│  │  ┌──────────────┐  ┌──────────────┐               │ │
│  │  │ Azure        │  │ Azure        │               │ │
│  │  │ Cosmos DB    │  │ Cognitive    │               │ │
│  │  │              │  │ Search       │               │ │
│  │  └──────────────┘  └──────────────┘               │ │
│  │                                                     │ │
│  │  ┌──────────────────────────────────┐             │ │
│  │  │ Azure Blob Storage                │             │ │
│  │  │ ├─ Papers                         │             │ │
│  │  │ ├─ Reports                        │             │ │
│  │  │ └─ Logs                           │             │ │
│  │  └──────────────────────────────────┘             │ │
│  │                                                     │ │
│  └─────────────────────────────────────────────────────┘ │
│                                                          │
│  ┌──────────────────────────────────────────────────┐  │
│  │  Azure Monitor & Application Insights             │  │
│  └──────────────────────────────────────────────────┘  │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

### Deployment Steps

#### 1. Create AKS Cluster

```bash
az group create --name ai-research-rg --location eastus

az aks create \
  --resource-group ai-research-rg \
  --name ai-research-aks \
  --node-count 2 \
  --vm-set-type VirtualMachineScaleSets \
  --load-balancer-sku standard \
  --enable-managed-identity \
  --network-plugin azure \
  --network-policy azure

az aks get-credentials --resource-group ai-research-rg --name ai-research-aks
```

#### 2. Create Azure Container Registry

```bash
az acr create \
  --resource-group ai-research-rg \
  --name airesearchacr \
  --sku Standard

az acr build \
  --registry airesearchacr \
  --image ai-research-platform:latest \
  --file infrastructure/docker/Dockerfile \
  .
```

#### 3. Create Azure SQL Database

```bash
az sql server create \
  --name ai-research-sqlserver \
  --resource-group ai-research-rg \
  --location eastus \
  --admin-user postgres \
  --admin-password {STRONG_PASSWORD}

az sql db create \
  --server ai-research-sqlserver \
  --name ai_research \
  --resource-group ai-research-rg
```

#### 4. Deploy to AKS with Helm

```bash
# Create namespace
kubectl create namespace ai-research

# Install the application
helm install ai-research ./infrastructure/kubernetes/chart \
  --namespace ai-research \
  --set image.repository=airesearchacr.azurecr.io/ai-research-platform \
  --set database.connectionString="postgresql://..." \
  --set googleApiKey="${GOOGLE_API_KEY}"
```

### Azure Cost Optimization

- **AKS (2 Standard_B2s nodes)**: ~$80/month
- **Azure SQL DB**: ~$50-100/month
- **Azure Cache for Redis**: ~$30-50/month
- **Blob Storage**: ~$10-20/month

**Estimated Monthly Cost**: $170-250

## Kubernetes Deployment

### Helm Chart Structure

```
infrastructure/kubernetes/chart/
├── Chart.yaml
├── values.yaml
├── templates/
│   ├── deployment.yaml
│   ├── service.yaml
│   ├── configmap.yaml
│   ├── secret.yaml
│   ├── ingress.yaml
│   ├── hpa.yaml
│   └── pdb.yaml
```

### Scaling Configuration

```yaml
# Horizontal Pod Autoscaler
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: ai-research-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: ai-research-api
  minReplicas: 2
  maxReplicas: 10
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
    - type: Resource
      resource:
        name: memory
        target:
          type: Utilization
          averageUtilization: 80
```

## Security Considerations

### 1. Secrets Management

```bash
# AWS Secrets Manager
aws secretsmanager create-secret \
  --name ai-research/google-api-key \
  --secret-string "{GOOGLE_API_KEY}"

# Azure Key Vault
az keyvault create --name ai-research-kv --resource-group ai-research-rg
az keyvault secret set --vault-name ai-research-kv --name google-api-key --value {GOOGLE_API_KEY}
```

### 2. Network Security

- Use VPC/VNET isolation
- Implement security groups/NSGs
- Enable WAF (Web Application Firewall)
- Use private endpoints for databases

### 3. Data Encryption

- Encryption in transit: TLS 1.3
- Encryption at rest: AWS KMS / Azure Key Vault
- Database encryption enabled
- S3/Blob Storage encryption

### 4. Access Control

- IAM roles with least privilege
- API authentication (API Key / OAuth2)
- Rate limiting and DDoS protection
- Audit logging (CloudTrail / Azure Activity Log)

### 5. Compliance

- SOC 2 Type II compliance
- GDPR data handling
- HIPAA if handling sensitive data
- Regular security audits

---

For more details, see [Architecture Documentation](ARCHITECTURE.md).

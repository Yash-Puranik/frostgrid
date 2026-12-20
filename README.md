# FrostGrid

**Cloud-native relief inventory coordination and allocation platform.**

FrostGrid is a centralized inventory coordination platform designed to help multiple relief centres request and receive resources from a shared inventory pool.

It addresses a fundamental coordination problem: when multiple relief centres request limited resources simultaneously, how can allocations be processed consistently without allocating more stock than is actually available?

FrostGrid uses a centralized allocation mechanism backed by Amazon DynamoDB to maintain inventory consistency, while asynchronous event processing separates allocation from downstream notifications and background tasks.

## The Problem

During relief operations, multiple centres may require the same resources at the same time. Without a centralized inventory system, independent requests can lead to:

- Inconsistent inventory information.
- Duplicate or excessive allocations.
- Conflicting requests for limited resources.
- Delayed communication about allocation outcomes.
- Poor visibility into resource availability.

FrostGrid aims to address these challenges through centralized inventory coordination and controlled resource allocation.

## Core Features

- **Shared inventory visibility:** Relief centres access a common inventory pool.
- **Allocation requests:** Centres can submit requests for required resources.
- **Partial allocation:** When requested quantities exceed available stock, the system allocates what is available and records the unfulfilled remainder.
- **Concurrency-safe allocation:** Conditional writes and DynamoDB transactions protect inventory from over-allocation.
- **Event-driven processing:** Allocation events are routed independently to notification and background-processing services.
- **Centralized coordination:** A central application layer manages validation, allocation and inventory updates.

## Architecture

FrostGrid follows a three-tier application design with an event-driven backend architecture.

### 1. Presentation Layer
- Frontend application.
- Provides inventory visibility and request submission.
- Communicates with the backend through API Gateway.

### 2. Application Layer
- Amazon API Gateway.
- Central AWS Lambda function.
- Allocation and validation logic.
- DynamoDB repository/data-access layer.
- Background Lambda function.

### 3. Data Layer
- Amazon DynamoDB.
- Stores shared inventory and allocation request records.

### Event-Driven Components

- **Amazon EventBridge:** Routes allocation events to independent consumers.
- **Amazon SNS:** Handles notification distribution.
- **Amazon SQS:** Queues background-processing messages.
- **Background Lambda:** Processes messages received from SQS.
- **AWS IAM:** Controls service permissions through execution roles.
- **Amazon CloudWatch:** Provides logging, metrics and monitoring.

### Request Lifecycle

1. A relief centre submits an allocation request through the frontend.
2. API Gateway forwards the request to the Central Coordination Lambda.
3. The Lambda validates the request and calculates the allocatable quantity.
4. DynamoDB transactions update inventory and record the allocation.
5. The Central Lambda publishes an allocation event.
6. EventBridge routes the event to SNS and SQS.
7. SNS distributes notifications to subscribers.
8. SQS triggers the Background Lambda for asynchronous processing.

## Allocation Logic

FrostGrid uses a shared inventory pool.

The allocation calculation is:

`Allocated Quantity = min(Requested Quantity, Available Quantity)`

For example, consider an inventory containing 500 blankets.

| Centre | Requested | Allocated | Unfulfilled |
|---|---:|---:|---:|
| Centre A | 120 | 120 | 0 |
| Centre B | 450 | 380 | 70 |

After both allocations, the available inventory is zero.

The remaining 70 blankets requested by Centre B stay unfulfilled. FrostGrid does not automatically reallocate them when new stock arrives.

DynamoDB conditional operations and transactions are used to ensure that competing requests cannot independently allocate the same available stock.

## Technology Stack

| Area | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python |
| Application compute | AWS Lambda |
| API management | Amazon API Gateway |
| Database | Amazon DynamoDB |
| Event routing | Amazon EventBridge |
| Notifications | Amazon SNS |
| Message queue | Amazon SQS |
| Background processing | AWS Lambda |
| Monitoring | Amazon CloudWatch |
| Access control | AWS IAM |
| Local AWS simulation | LocalStack |
| Containers | Docker, Docker Compose |
| CI/CD | GitHub Actions |
| Infrastructure as Code | Terraform (infrastructure implementation maintained separately; to be implemented) |

## Repository Structure

```text
FrostGrid/
├── backend/
│   ├── app/
│   │   ├── allocation.py
│   │   ├── config.py
│   │   ├── errors.py
│   │   ├── repository.py
│   │   ├── service.py
│   │   └── validation.py
│   ├── central_lambda/
│   │   └── handler.py
│   ├── background_lambda/
│   │   └── handler.py
│   ├── scripts/
│   │   ├── provision_localstack.py
│   │   └── seed_inventory.py
│   ├── tests/
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── frontend/
│   ├── public/
│   │   ├── index.html
│   │   └── app.js
│   ├── package.json
│   ├── package-lock.json
│   ├── Dockerfile
│   └── .dockerignore
├── docs/
│   ├── api-contract.md
│   └── architecture.md
├── compose.yml
├── .gitignore
└── README.md
```


## Testing and CI/CD

The project uses automated workflows to validate the application and its infrastructure-related configuration.

The CI workflow is intended to:

- Install backend dependencies.
- Run Python unit tests.
- Validate Python syntax.
- Install frontend dependencies.
- Build the frontend.
- Build Docker images.
- Validate Docker Compose configuration.
- Scan container images for vulnerabilities.

The integration workflow uses LocalStack to provision and verify local AWS resources.

## Design Considerations

FrostGrid is designed around a centralized inventory source of truth and concurrency-safe allocation.

Important considerations for further development include:

- Idempotent request handling.
- Safe retry handling for asynchronous consumers.
- Event delivery recovery when database transactions succeed but event publishing fails.
- Dead-letter queues and failure monitoring.
- Least-privilege IAM policies.
- Transactional outbox implementation for reliable event publication.

## Project Scope

FrostGrid focuses on inventory visibility, allocation requests, shared inventory coordination and allocation notifications.

It is not intended to be a complete relief logistics platform. Volunteer management, delivery routing and physical distribution management are outside the current scope.

**Project status:** Application implementation and local integration are under development. Full AWS deployment and infrastructure automation are separate implementation stages.

## Credits

**Project Creator & Primary Developer — Yash Puranik**

Responsible for the project concept, architecture design and decisions, technical direction, implementation, AWS service integration, testing, and overall development of FrostGrid.

**AI Assistance — ChatGPT by OpenAI**

Used as a supporting tool for architectural discussions, AWS concept explanations, technical research, debugging assistance, implementation guidance, and documentation preparation. All architectural decisions, code integration, testing, and final project decisions were reviewed and handled by the project developer.

**Technologies & Tools**

FrostGrid is built using open-source technologies and AWS-compatible services, including LocalStack, Docker, Python, AWS Lambda, Amazon DynamoDB, API Gateway, EventBridge, SNS, SQS, and GitHub Actions.

All respective technologies, frameworks, and services belong to their respective owners.

---

**FrostGrid — Coordinating resources when availability matters.**

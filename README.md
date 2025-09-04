# RegAssure AI - Compliance-as-a-Service Platform

RegAssure AI is an integrated, AI-powered, multi-tenant Software-as-a-Service (SaaS) platform designed to provide a comprehensive compliance, surveillance, and reporting solution for India's small and medium-sized (SMB) stockbrokers.  
It directly addresses the escalating cost and complexity of SEBI's regulatory mandates by leveraging artificial intelligence to automate surveillance and regulatory interpretation, making advanced compliance technology both affordable and accessible.

The project is built on a modern microservices architecture, with each component containerized using Docker for a consistent development and deployment environment.

---

## Technology Stack

The platform is built on a curated selection of best-in-class, open-source technologies, each chosen to fulfill a specific role within a modern, scalable, and cost-effective microservices architecture.

| Architectural Layer   | Selected Technology    | Primary Role |
|-----------------------|------------------------|--------------|
| Frontend Framework    | React                 | Building the user-facing dashboard. |
| UI Component Library  | MUI (Material-UI)     | Accelerating frontend development. |
| API Gateway / BFF     | FastAPI               | Exposing a unified API to the frontend. |
| Data Ingestion        | Apache Kafka          | Central message bus for all real-time data. |
| Alerting/Surveillance | Python / Scikit-learn | Consuming trade data and detecting anomalies. |
| RAG / Copilot Service | LangChain / Mistral   | Powering the conversational AI chatbot. |
| Time-Series Database  | TimescaleDB           | Storing and querying high-frequency trade data. |
| Relational Database   | PostgreSQL            | Storing tenant, user, and application state data. |
| Vector Database       | Milvus                | Storing document embeddings for the RAG system. |
| Containerization      | Docker                | Packaging each microservice into a portable container. |
| Orchestration         | Docker Compose / Kubernetes | Managing the multi-container application. |

---

## Project Setup and Installation

### Prerequisites
- Docker  
- Docker Compose  
- Git  

### 1. Clone the Repository
Clone the project to your local machine.
```
git clone <your-repository-url>
cd regassure-ai
```
### 2. Create Environment File
Create a `.env` file in the project root by copying the example template. This file contains all the necessary environment variables for the services.
```
cp .env.example .env
```
**Note:** You can modify the default credentials in the `.env` file if needed.

### 3. Add Sample Data for RAG Service
For the **Compliance Copilot** to function, you must add a knowledge source.  
- Place at least one PDF document inside the `rag-service/data/` directory.

### 4. Build and Run the Application
Use Docker Compose to build the images for all services and run the containers in detached mode.
```
docker-compose up --build -d
```

This command will:
- Pull the required base images (PostgreSQL, Kafka, etc.).  
- Build the custom images for the `api-gateway`, `alerting-service`, `rag-service`, and `frontend`.  
- Start all containers and connect them to a shared Docker network.  

### 5. Ingest Data into the Vector Database
After the containers are running, execute a one-time script to process your PDF documents and load them into the **Milvus** vector database.
```
docker-compose exec rag-service python app/ingest.py
```
Wait for the script to confirm that data ingestion is complete.

---

## How to Use the Application

- **Access the Frontend:** Open your web browser and navigate to [http://localhost:3000](http://localhost:3000).  
- **Register a User:** Use the "Register" tab to create a new tenant and user account (e.g., Tenant: `BrokerA`, User: `testuser`, Pass: `password`).  
- **Log In:** Log in with the credentials you just created.  
- **Explore the Dashboard:**
  - **Submit a Trade:** Use the form to submit a sample trade. To trigger an alert, submit a trade with a quantity over `100,000`.  
  - **View Alerts:** See the generated alert appear in the **"Alert Triage Center"** within a few seconds.  
  - **Interact with the Copilot:** Ask the **Compliance Copilot** a question related to the content of the PDF you added.  
  - **Check Analytics:** As alerts are generated, the **"Platform Analytics"** charts will update automatically.  

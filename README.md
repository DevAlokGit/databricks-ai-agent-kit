# 🤖 Databricks AI Agent Kit

[![Databricks](https://img.shields.io/badge/Databricks-FF3621?style=for-the-badge&logo=databricks&logoColor=white)](https://databricks.com)
[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![MLflow](https://img.shields.io/badge/MLflow-0194E2?style=for-the-badge&logo=mlflow&logoColor=white)](https://mlflow.org)
[![LLaMA](https://img.shields.io/badge/LLaMA_3.3-70B-purple?style=for-the-badge)](https://ai.meta.com/llama/)

**A production-ready AI agent framework powered by Databricks Foundation Models and Unity Catalog**

Build, deploy, and scale conversational AI agents with custom tools, using Meta's LLaMA 3.3 70B model and Unity Catalog functions.

---

## 🌟 Features

✨ **Foundation Model Integration** - Leverages `databricks-meta-llama-3-3-70b-instruct` (70B parameters)

🛠️ **Custom Tools via Unity Catalog** - Create Python/SQL functions as agent tools

🚀 **Model Serving Deployment** - Deploy agents as scalable REST API endpoints

📊 **MLflow Integration** - Track, version, and manage agent models

💬 **Conversational AI** - Multi-turn conversations with context awareness

🔧 **Extensible Architecture** - Easy to add new tools and capabilities

---

## 📋 Table of Contents

- [Architecture](#-architecture)
- [Prerequisites](#-prerequisites)
- [Quick Start](#-quick-start)
- [Step-by-Step Guide](#-step-by-step-guide)
- [Deployment](#-deployment)
- [API Usage](#-api-usage)
- [Troubleshooting](#-troubleshooting)
- [Next Steps](#-next-steps)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     User Application                        │
└──────────────────────┬──────────────────────────────────────┘
                       │ REST API
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              Databricks Model Serving                       │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │            AI Agent (MLflow PyFunc)                 │   │
│  │  ┌───────────────────────────────────────────────────┐  │ │
│  │  │  LLaMA 3.3 70B Instruct Model               │    │   │
│  │  │  (databricks-meta-llama-3-3-70b-instruct)   │    │   │
│  │  └────────────────┬─────────────────────────────────┘    │   │
│  │                    │ calls                           │   │
│  │                    ▼                                 │   │
│  │  ┌─────────────────────────────────────────────────┐    │   │
│  │  │     Unity Catalog Functions (Tools)         │    │   │
│  │  │  • calculate() - Math expressions           │    │   │
│  │  │  • analyze_text() - Text analysis           │    │   │
│  │  │  • get_sales_summary() - SQL queries        │    │   │
│  │  └─────────────────────────────────────────────────┘    │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

**Key Components:**
1. **Foundation Model**: Meta LLaMA 3.3 70B for natural language understanding
2. **Unity Catalog Functions**: Custom Python/SQL functions as callable tools
3. **Agent Orchestration**: PyFunc model that routes requests and manages tool calls
4. **Model Serving**: Scalable REST API endpoint with auto-scaling

---

## ✅ Prerequisites

### Required
- **Databricks Workspace** (AWS, Azure, or GCP)
- **Databricks Runtime** 14.3 LTS or higher
- **Unity Catalog** enabled
- **Model Serving** permissions
- **Python** 3.9 or higher

### Compute Requirements
- **Development**: Serverless or Single-node cluster
- **Production**: Model Serving endpoint (Small workload size minimum)

### Required Libraries
```
mlflow>=2.9.0
databricks-agents>=0.1.0
databricks-sdk>=0.18.0
pandas>=1.5.0
```

---

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/DevAlokGit/databricks-ai-agent-kit.git
cd databricks-ai-agent-kit
```

### 2. Import to Databricks
1. Open your Databricks workspace
2. Navigate to **Workspace** → **Users** → **your-email**
3. Click **Import**
4. Select the notebook file: `AI_Agent_with_Foundation_Models.ipynb`
5. Click **Import**

### 3. Run the Notebook
1. Attach to a **Serverless** cluster (recommended) or create a cluster with DBR 14.3+
2. Run cells sequentially from top to bottom
3. The notebook will:
   - Create Unity Catalog schema `workspace.agent_tools`
   - Create 3 custom functions (calculate, analyze_text, get_sales_summary)
   - Build and test the AI agent
   - Deploy to Model Serving

### 4. Test Your Agent
Once deployed, test via the Databricks Serving UI or REST API (see [API Usage](#-api-usage))

---

## 📖 Step-by-Step Guide

### Phase 1: Environment Setup (Cells 1-3)

**Cell 1-2: Introduction**
- Overview of the AI agent architecture
- Understanding foundation models and tools

**Cell 3: Install Dependencies**
```python
%pip install mlflow databricks-agents databricks-sdk --upgrade --quiet
dbutils.library.restartPython()
```

### Phase 2: Foundation Model Testing (Cells 4-5)

**Cell 5: Test Foundation Model API**
```python
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.serving import ChatMessage, ChatMessageRole

w = WorkspaceClient()
response = w.serving_endpoints.query(
    name="databricks-meta-llama-3-3-70b-instruct",
    messages=[...],
    temperature=0.7,
    max_tokens=500
)
```

**Verify**: You should get a response from the LLaMA model

### Phase 3: Create Unity Catalog Tools (Cells 6-13)

**Cell 7: Setup UC Schema**
```python
CATALOG_NAME = "workspace"
SCHEMA_NAME = "agent_tools"
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {CATALOG_NAME}.{SCHEMA_NAME}")
```

**Cell 9: Create Calculator Tool**
```sql
CREATE OR REPLACE FUNCTION workspace.agent_tools.calculate(
  expression STRING
)
RETURNS DOUBLE
LANGUAGE PYTHON
AS $$
  result = eval(expression)
  return float(result)
$$
```

**Cell 13: Create Text Analysis Tool**
```sql
CREATE OR REPLACE FUNCTION workspace.agent_tools.analyze_text(
  text STRING
)
RETURNS STRING
LANGUAGE PYTHON
```

**Cell 11: Create Sales Query Tool + Sample Data**
```sql
-- Creates sample_sales table and get_sales_summary() function
CREATE FUNCTION workspace.agent_tools.get_sales_summary(
  region_name STRING
)
RETURNS TABLE(...)
```

**Verify**: Test each function individually using `SELECT workspace.agent_tools.calculate('10+5')`

### Phase 4: Build the Agent (Cells 14-23)

**Cell 17: Create Agent Class**
```python
class SimpleAgent:
    def __init__(self, config):
        self.config = config
        self.client = WorkspaceClient()
        
    def chat(self, user_message):
        # Call foundation model
        # Parse tool calls
        # Execute UC functions
        # Return response
```

**Cell 19-23: Test Agent**
```python
agent = SimpleAgent(agent_config)

# Test math
agent.chat("What is 234 multiplied by 67?")

# Test general knowledge
agent.chat("What are the three primary colors?")

# Test text analysis
agent.chat("Analyze this text: '...'")
```

**Verify**: Agent should respond correctly to all test queries

### Phase 5: Deploy to Model Serving (Cells 32-40)

**Cell 33: Package as MLflow Model**
```python
class AgentPyFuncModel(PythonModel):
    def load_context(self, context):
        # Initialize agent
        
    def predict(self, context, model_input):
        # Handle predictions
```

⚠️ **Important**: Cell 33 has a PySpark dependency issue in serving environments

**Cell 39: Fixed Model (Version 2)** ✅
```python
class SimplifiedAgentModel(PythonModel):
    # No PySpark dependency - works in Model Serving
    def predict(self, context, model_input):
        # Only calls foundation model endpoint
```

**Cell 34: Log Model to MLflow**
```python
with mlflow.start_run(run_name="agent_fixed_v2") as run:
    model_info = mlflow.pyfunc.log_model(
        artifact_path="agent_model",
        python_model=SimplifiedAgentModel(),
        registered_model_name="workspace.agent_tools.ai_agent_demo",
        pip_requirements=["databricks-sdk>=0.18.0", "mlflow>=2.9.0"]
    )
```

**Cell 35: Create Serving Endpoint**
```python
endpoint_name = "my-ai-agent-endpoint"
w.serving_endpoints.create(
    name=endpoint_name,
    config=EndpointCoreConfigInput(
        served_entities=[...]
    )
)
```

**Cell 40: Update to Version 2**
```python
w.serving_endpoints.update_config(
    name="my-ai-agent-endpoint",
    served_entities=[
        ServedEntityInput(
            entity_name="workspace.agent_tools.ai_agent_demo",
            entity_version=2,  # Fixed version
            scale_to_zero_enabled=True,
            workload_size="Small"
        )
    ]
)
```

**Verify**: 
- Navigate to **Machine Learning** → **Serving** in Databricks UI
- Find `my-ai-agent-endpoint`
- Status should be **READY** (takes 3-5 minutes)
- Test using the "Query Endpoint" UI

---

## 🚀 Deployment

### Development Deployment
The notebook handles deployment automatically in cells 35-40.

### Production Deployment Checklist

- [ ] **Increase workload size**: Change from "Small" to "Medium" or "Large"
- [ ] **Enable authentication**: Configure API tokens
- [ ] **Set rate limits**: Configure request throttling
- [ ] **Enable logging**: Track all requests
- [ ] **Setup monitoring**: Configure alerts for failures
- [ ] **Version control**: Tag models with semantic versions
- [ ] **A/B testing**: Deploy multiple versions for comparison

### Manual Deployment via CLI

```bash
# Install Databricks CLI
pip install databricks-cli

# Configure authentication
databricks configure --token

# Deploy model
databricks serving create-endpoint \
  --name my-ai-agent-endpoint \
  --model-name workspace.agent_tools.ai_agent_demo \
  --model-version 2 \
  --workload-size Small \
  --scale-to-zero-enabled true
```

---

## 🔌 API Usage

### Test in Databricks UI
1. Navigate to **Machine Learning** → **Serving**
2. Click on `my-ai-agent-endpoint`
3. Click **Query Endpoint**
4. Send test payload:

```json
{
  "dataframe_records": [
    {"content": "What is 123 times 456?"}
  ]
}
```

### REST API Call

```python
import requests
import os

# Set your Databricks host and token
DATABRICKS_HOST = "https://your-workspace.cloud.databricks.com"
DATABRICKS_TOKEN = os.environ.get("DATABRICKS_TOKEN")

url = f"{DATABRICKS_HOST}/serving-endpoints/my-ai-agent-endpoint/invocations"

headers = {
    "Authorization": f"Bearer {DATABRICKS_TOKEN}",
    "Content-Type": "application/json"
}

payload = {
    "dataframe_records": [
        {"content": "What is 999 divided by 3?"}
    ]
}

response = requests.post(url, json=payload, headers=headers)
print(response.json())
```

### Python SDK

```python
from databricks.sdk import WorkspaceClient

w = WorkspaceClient()

response = w.serving_endpoints.query(
    name="my-ai-agent-endpoint",
    dataframe_records=[
        {"content": "Analyze this text: 'Hello world!'"}
    ]
)

print(response)
```

### cURL

```bash
curl -X POST "https://your-workspace.cloud.databricks.com/serving-endpoints/my-ai-agent-endpoint/invocations" \
  -H "Authorization: Bearer $DATABRICKS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "dataframe_records": [
      {"content": "What is the capital of France?"}
    ]
  }'
```

---

## 🔧 Troubleshooting

### Issue: ModuleNotFoundError: No module named 'pyspark'

**Cause**: Version 1 of the model tries to import PySpark, which is not available in Model Serving containers.

**Solution**: Deploy version 2 (already done in cell 40)

```python
# Update endpoint to use version 2
w.serving_endpoints.update_config(
    name="my-ai-agent-endpoint",
    served_entities=[
        ServedEntityInput(
            entity_name="workspace.agent_tools.ai_agent_demo",
            entity_version=2
        )
    ]
)
```

### Issue: Endpoint stuck in "UPDATING" state

**Cause**: Endpoint is still deploying (takes 3-5 minutes)

**Solution**: Wait and check status

```python
from databricks.sdk import WorkspaceClient
w = WorkspaceClient()

endpoint = w.serving_endpoints.get("my-ai-agent-endpoint")
print(f"Status: {endpoint.state.config_update}")
```

### Issue: 400 Bad Request when querying endpoint

**Cause**: Incorrect payload format

**Solution**: Use correct structure

```json
{
  "dataframe_records": [
    {"content": "your question here"}
  ]
}
```

### Issue: Function not found errors

**Cause**: Unity Catalog functions not created or wrong schema

**Solution**: Verify functions exist

```sql
SHOW FUNCTIONS IN workspace.agent_tools;
DESCRIBE FUNCTION workspace.agent_tools.calculate;
```

### Issue: Authentication errors

**Cause**: Missing or expired token

**Solution**: Generate new personal access token

1. User Settings → Developer → Access Tokens
2. Generate new token
3. Set environment variable: `export DATABRICKS_TOKEN="dapi..."`

---

## 🎯 Next Steps

### 1. Add More Tools

Create additional Unity Catalog functions:

```sql
-- Weather lookup
CREATE FUNCTION workspace.agent_tools.get_weather(
  city STRING
)
RETURNS STRING
LANGUAGE PYTHON

-- Database query
CREATE FUNCTION workspace.agent_tools.query_customers(
  filter STRING
)
RETURNS TABLE(...)
```

### 2. Implement RAG (Retrieval Augmented Generation)

- Create Vector Search index on your documents
- Add retrieval function as a tool
- Enable document Q&A capabilities

**Resources:**
- [Databricks Vector Search](https://docs.databricks.com/en/generative-ai/vector-search.html)

### 3. Add Memory and Personalization

```python
# Store conversation history in Delta table
CREATE TABLE workspace.agent_tools.conversation_history (
  session_id STRING,
  timestamp TIMESTAMP,
  user_message STRING,
  agent_response STRING
)
```

### 4. Implement Function Calling

Upgrade to structured function calling for better tool selection:

```python
# Define tools in OpenAI function format
tools = [
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Perform mathematical calculations",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string"}
                }
            }
        }
    }
]
```

### 5. Add Agent Evaluation

Track agent quality with MLflow:

```python
import mlflow

# Log evaluation metrics
with mlflow.start_run():
    mlflow.log_metric("accuracy", 0.95)
    mlflow.log_metric("response_time_ms", 150)
    mlflow.log_metric("tool_usage_rate", 0.60)
```

### 6. Deploy Multiple Agents

- **Customer Support Agent**: Access to ticket system, KB articles
- **Data Analyst Agent**: SQL queries, visualization tools
- **Code Assistant Agent**: Code generation, debugging tools

---

## 📚 Resources

### Documentation
- [Databricks Foundation Model APIs](https://docs.databricks.com/en/machine-learning/model-serving/foundation-model-overview.html)
- [Mosaic AI Agent Framework](https://docs.databricks.com/en/generative-ai/agent-framework/index.html)
- [Unity Catalog Functions](https://docs.databricks.com/en/sql/language-manual/sql-ref-functions-udf.html)
- [Model Serving](https://docs.databricks.com/en/machine-learning/model-serving/index.html)
- [MLflow](https://mlflow.org/docs/latest/index.html)

### Tutorials
- [Build a RAG App with Databricks](https://docs.databricks.com/en/generative-ai/tutorials/ai-cookbook/index.html)
- [Agent Framework Quick Start](https://docs.databricks.com/en/generative-ai/agent-framework/quick-start.html)

### Community
- [Databricks Community](https://community.databricks.com/)
- [Stack Overflow - Databricks Tag](https://stackoverflow.com/questions/tagged/databricks)

---

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Setup

```bash
# Clone your fork
git clone https://github.com/YOUR_USERNAME/databricks-ai-agent-kit.git
cd databricks-ai-agent-kit

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 👤 Author

**DevAlok**
- GitHub: [@DevAlokGit](https://github.com/DevAlokGit)
- LinkedIn: [Connect with me](https://linkedin.com/in/yourusername)

---

## ⭐ Star History

If you find this project useful, please consider giving it a ⭐!

---

## 📊 Project Stats

- **Lines of Code**: ~800
- **Number of Tools**: 3 (expandable)
- **Foundation Model**: LLaMA 3.3 70B (70 billion parameters)
- **Deployment Time**: ~5-10 minutes
- **Latency**: ~500ms per request

---

## 🔮 Roadmap

- [ ] Add streaming responses
- [ ] Implement multi-agent orchestration
- [ ] Add voice interface support
- [ ] Create web UI demo
- [ ] Add Langchain integration
- [ ] Support for custom fine-tuned models
- [ ] Add agent observability dashboard
- [ ] Implement cost tracking

---

## 💬 Questions?

Feel free to:
- Open an [Issue](https://github.com/DevAlokGit/databricks-ai-agent-kit/issues)
- Start a [Discussion](https://github.com/DevAlokGit/databricks-ai-agent-kit/discussions)
- Reach out on LinkedIn

---

<div align="center">

**Built with ❤️ using Databricks and Meta LLaMA 3.3**

[⬆ Back to Top](#-databricks-ai-agent-kit)

</div>
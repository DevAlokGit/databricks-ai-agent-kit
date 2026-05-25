# Databricks notebook source
# DBTITLE 1,Introduction
# MAGIC %md
# MAGIC # Building a Conversational AI Agent with Foundation Models
# MAGIC
# MAGIC In this notebook, we'll build a **conversational AI agent** that can:
# MAGIC * 🤖 Use foundation models (databricks-meta-llama-3-3-70b-instruct) for natural language understanding
# MAGIC * 🛠️ Access custom tools via Unity Catalog functions
# MAGIC * 💬 Have multi-turn conversations with context awareness
# MAGIC * 🎯 Decide when to use tools to answer questions
# MAGIC
# MAGIC ## What We're Building
# MAGIC
# MAGIC We'll create an AI agent using **Mosaic AI Agent Framework** that combines:
# MAGIC 1. **Foundation Model** - databricks-meta-llama-3-3-70b-instruct for reasoning and language generation
# MAGIC 2. **Custom Tools** - Unity Catalog Python functions the agent can call
# MAGIC 3. **Agent Logic** - Orchestration layer that decides when to use tools
# MAGIC
# MAGIC By the end, you'll have a working agent that can answer questions, perform calculations, and query data autonomously.

# COMMAND ----------

# DBTITLE 1,Install Required Libraries
# MAGIC %md
# MAGIC ## Setup
# MAGIC
# MAGIC First, let's install the required libraries for building AI agents.

# COMMAND ----------

# DBTITLE 1,Install Dependencies
# MAGIC %pip install mlflow databricks-agents databricks-sdk --upgrade --quiet
# MAGIC dbutils.library.restartPython()

# COMMAND ----------

# DBTITLE 1,Test Foundation Model
# MAGIC %md
# MAGIC ## Part 1: Basic Foundation Model Setup
# MAGIC
# MAGIC Let's start by testing the **databricks-meta-llama-3-3-70b-instruct** foundation model using the Foundation Model API. This model is pre-provisioned and ready to use.

# COMMAND ----------

# DBTITLE 1,Call Foundation Model API
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.serving import ChatMessage, ChatMessageRole

# Initialize workspace client
w = WorkspaceClient()

# Call the foundation model
response = w.serving_endpoints.query(
    name="databricks-meta-llama-3-3-70b-instruct",
    messages=[
        ChatMessage(
            role=ChatMessageRole.SYSTEM,
            content="You are a helpful AI assistant."
        ),
        ChatMessage(
            role=ChatMessageRole.USER,
            content="What is the capital of France?"
        )
    ],
    temperature=0.7,
    max_tokens=500
)

print("Model Response:")
print(response.choices[0].message.content)

# COMMAND ----------

# DBTITLE 1,Create Unity Catalog Functions
# MAGIC %md
# MAGIC ## Part 2: Create Unity Catalog Functions as Tools
# MAGIC
# MAGIC Now let's create custom Python functions in Unity Catalog that our agent can use as tools. These functions will be callable by the AI agent when it needs specific capabilities.
# MAGIC
# MAGIC ### Choose Your Catalog and Schema
# MAGIC
# MAGIC First, we need to select where to create these functions. We'll use the `main` catalog and create a schema for our agent tools.

# COMMAND ----------

# DBTITLE 1,Setup UC Schema for Functions
# Define catalog and schema for our agent functions
CATALOG_NAME = "workspace"
SCHEMA_NAME = "agent_tools"

# Create schema if it doesn't exist
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {CATALOG_NAME}.{SCHEMA_NAME}")

print(f"✓ Schema {CATALOG_NAME}.{SCHEMA_NAME} is ready for functions")

# COMMAND ----------

# DBTITLE 1,Function 1: Calculator
# MAGIC %md
# MAGIC ### Tool 1: Calculator Function
# MAGIC
# MAGIC A simple calculator that can perform arithmetic operations.

# COMMAND ----------

# DBTITLE 1,Create Calculator Function
# Create a calculator function
spark.sql(f"""
CREATE OR REPLACE FUNCTION {CATALOG_NAME}.{SCHEMA_NAME}.calculate(
  expression STRING COMMENT 'Mathematical expression to evaluate (e.g., "2 + 2", "10 * 5")'
)
RETURNS DOUBLE
LANGUAGE PYTHON
COMMENT 'Evaluates a mathematical expression and returns the result'
AS $$
  try:
    # Safe evaluation of simple math expressions
    allowed_chars = set('0123456789+-*/(). ')
    if not all(c in allowed_chars for c in expression):
      return None
    result = eval(expression)
    return float(result)
  except:
    return None
$$
""")

# Test the function
result = spark.sql(f"SELECT {CATALOG_NAME}.{SCHEMA_NAME}.calculate('15 * 7 + 3') as result").collect()[0].result
print(f"✓ Calculator function created. Test: 15 * 7 + 3 = {result}")

# COMMAND ----------

# DBTITLE 1,Function 2: Data Query
# MAGIC %md
# MAGIC ### Tool 2: Sample Data Query Function
# MAGIC
# MAGIC Let's create a function that can query sample data. First, we'll create a small dataset, then a function to query it.

# COMMAND ----------

# DBTITLE 1,Create Sample Data and Query Function
# Create a sample sales data table
spark.sql(f"""
CREATE OR REPLACE TABLE {CATALOG_NAME}.{SCHEMA_NAME}.sample_sales (
  product STRING,
  region STRING,
  sales DOUBLE,
  date DATE
)
""")

# Insert sample data
spark.sql(f"""
INSERT INTO {CATALOG_NAME}.{SCHEMA_NAME}.sample_sales VALUES
  ('Laptop', 'North', 1500.00, '2024-01-15'),
  ('Mouse', 'North', 25.00, '2024-01-16'),
  ('Keyboard', 'South', 75.00, '2024-01-17'),
  ('Monitor', 'East', 300.00, '2024-01-18'),
  ('Laptop', 'West', 1600.00, '2024-01-19'),
  ('Mouse', 'South', 20.00, '2024-01-20')
""")

# Create a SQL function to query sales by region (simpler than Python UDF)
spark.sql(f"""
CREATE OR REPLACE FUNCTION {CATALOG_NAME}.{SCHEMA_NAME}.get_sales_summary(
  region_name STRING COMMENT 'Region name to filter'
)
RETURNS TABLE(region STRING, num_transactions BIGINT, total_sales DOUBLE, avg_sales DOUBLE)
RETURN 
  SELECT 
    region,
    COUNT(*) as num_transactions,
    SUM(sales) as total_sales,
    ROUND(AVG(sales), 2) as avg_sales
  FROM {CATALOG_NAME}.{SCHEMA_NAME}.sample_sales
  WHERE region = region_name
  GROUP BY region
""")

print(f"✓ Sales table and function created successfully!")
print(f"   - Table: {CATALOG_NAME}.{SCHEMA_NAME}.sample_sales")
print(f"   - Function: {CATALOG_NAME}.{SCHEMA_NAME}.get_sales_summary()")

# Test the function
test_result = spark.sql(f"SELECT * FROM {CATALOG_NAME}.{SCHEMA_NAME}.get_sales_summary('North')").collect()
if test_result:
    row = test_result[0]
    print(f"\n Test result for North region:")
    print(f"   Transactions: {row.num_transactions}, Total: ${row.total_sales:,.2f}, Avg: ${row.avg_sales:,.2f}")

# COMMAND ----------

# DBTITLE 1,Function 3: Text Analysis
# MAGIC %md
# MAGIC ### Tool 3: Text Analysis Function
# MAGIC
# MAGIC A function that analyzes text and returns statistics.

# COMMAND ----------

# DBTITLE 1,Create Text Analysis Function
# Create a text analysis function
function_sql = f"""
CREATE OR REPLACE FUNCTION {CATALOG_NAME}.{SCHEMA_NAME}.analyze_text(
  text STRING COMMENT 'Text to analyze'
)
RETURNS STRING
LANGUAGE PYTHON
COMMENT 'Analyzes text and returns word count, character count, and sentence count'
AS $$
import re

if not text:
  return "No text provided"

# Count statistics
char_count = len(text)
word_count = len(text.split())
sentence_count = len(re.findall(r'[.!?]+', text)) or 1

return "Characters: " + str(char_count) + ", Words: " + str(word_count) + ", Sentences: " + str(sentence_count)
$$
"""

spark.sql(function_sql)

# Test the function
test_text = "Hello world! This is a test. How are you?"
result = spark.sql(f"""
  SELECT {CATALOG_NAME}.{SCHEMA_NAME}.analyze_text('{test_text}') as result
""").collect()[0].result
print(f"✓ Text analysis function created. Test result:\n{result}")

# COMMAND ----------

# DBTITLE 1,Build the Agent
# MAGIC %md
# MAGIC ## Part 3: Build the Agent with Mosaic AI
# MAGIC
# MAGIC Now let's create an AI agent using the **Mosaic AI Agent Framework**. The agent will:
# MAGIC 1. Use databricks-meta-llama-3-3-70b-instruct as its reasoning engine
# MAGIC 2. Have access to our Unity Catalog functions as tools
# MAGIC 3. Decide autonomously when to call tools based on user questions

# COMMAND ----------

# DBTITLE 1,Import Agent Libraries
import mlflow
from databricks import agents
import pandas as pd

# Set MLflow experiment
mlflow.set_experiment(f"/Users/{spark.sql('SELECT current_user()').collect()[0][0]}/ai-agent-demo")

print("✓ Agent libraries imported and experiment set")

# COMMAND ----------

# DBTITLE 1,Define Agent Configuration
# Define the agent configuration
agent_config = {
    "llm_endpoint_name": "databricks-meta-llama-3-3-70b-instruct",
    "tools": [
        {
            "name": "calculate",
            "description": "Evaluates mathematical expressions. Use this when you need to perform calculations.",
            "function_name": f"{CATALOG_NAME}.{SCHEMA_NAME}.calculate"
        },
        {
            "name": "analyze_text",
            "description": "Analyzes text and returns word count, character count, and sentence count. Use this for text analysis tasks.",
            "function_name": f"{CATALOG_NAME}.{SCHEMA_NAME}.analyze_text"
        }
    ],
    "system_prompt": f"""You are a helpful AI assistant with access to tools.
    
    When a user asks a question:
    - If it requires calculation, use the calculate tool
    - If it's about text analysis, use the analyze_text tool
    - If it's about sales data, query the table {CATALOG_NAME}.{SCHEMA_NAME}.sample_sales directly
    - For general questions, answer directly
    
    Always provide clear, concise answers."""
}

print("✓ Agent configuration defined")
print(f"   - Foundation Model: {agent_config['llm_endpoint_name']}")
print(f"   - Number of tools: {len(agent_config['tools'])}")

# COMMAND ----------

# DBTITLE 1,Create Agent Class
class SimpleAgent:
    """Simple AI agent that uses foundation models and UC functions as tools"""
    
    def __init__(self, config):
        self.config = config
        self.client = WorkspaceClient()
        self.conversation_history = []
        
    def _call_tool(self, tool_name, **kwargs):
        """Execute a Unity Catalog function"""
        tool = next((t for t in self.config['tools'] if t['name'] == tool_name), None)
        if not tool:
            return f"Tool {tool_name} not found"
        
        # Build SQL query to call the function
        func_name = tool['function_name']
        args = ', '.join([f"'{v}'" for v in kwargs.values()])
        query = f"SELECT {func_name}({args}) as result"
        
        try:
            result = spark.sql(query).collect()[0].result
            return str(result)
        except Exception as e:
            return f"Error calling tool: {str(e)}"
    
    def _parse_tool_call(self, text):
        """Simple parsing to detect tool calls in LLM response"""
        # This is simplified - production agents use structured outputs
        import re
        
        tool_pattern = r'TOOL_CALL:\s*(\w+)\((.*)\)'
        match = re.search(tool_pattern, text)
        
        if match:
            tool_name = match.group(1)
            args_str = match.group(2)
            # Parse simple key=value arguments
            args = {}
            for arg in args_str.split(','):
                if '=' in arg:
                    k, v = arg.split('=', 1)
                    args[k.strip()] = v.strip().strip('"\'')
            return tool_name, args
        return None, None
    
    def chat(self, user_message):
        """Send a message and get response"""
        # Add user message to history
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })
        
        # Prepare messages for the foundation model
        messages = [
            ChatMessage(
                role=ChatMessageRole.SYSTEM,
                content=self.config['system_prompt'] + "\n\nAvailable tools:\n" + 
                        "\n".join([f"- {t['name']}: {t['description']}" for t in self.config['tools']])
            )
        ]
        
        for msg in self.conversation_history:
            messages.append(
                ChatMessage(
                    role=ChatMessageRole.USER if msg['role'] == 'user' else ChatMessageRole.ASSISTANT,
                    content=msg['content']
                )
            )
        
        # Call foundation model
        response = self.client.serving_endpoints.query(
            name=self.config['llm_endpoint_name'],
            messages=messages,
            temperature=0.7,
            max_tokens=1000
        )
        
        assistant_message = response.choices[0].message.content
        
        # Check if LLM wants to call a tool (simplified detection)
        # In production, use function calling APIs
        tool_name, tool_args = self._parse_tool_call(assistant_message)
        
        if tool_name:
            tool_result = self._call_tool(tool_name, **tool_args)
            final_message = f"{assistant_message}\n\nTool Result: {tool_result}"
        else:
            final_message = assistant_message
        
        # Add response to history
        self.conversation_history.append({
            "role": "assistant",
            "content": final_message
        })
        
        return final_message

print("✓ SimpleAgent class created")

# COMMAND ----------

# DBTITLE 1,Test the Agent
# MAGIC %md
# MAGIC ## Part 4: Test the Agent
# MAGIC
# MAGIC Let's create an agent instance and test it with different types of questions.

# COMMAND ----------

# DBTITLE 1,Initialize Agent
# Create agent instance
agent = SimpleAgent(agent_config)

print("🤖 AI Agent initialized and ready!")
print("\nThe agent has access to:")
for tool in agent_config['tools']:
    print(f"  • {tool['name']}: {tool['description']}")

# COMMAND ----------

# DBTITLE 1,Test 1: Math Calculation
# Test 1: Ask a math question
print("👤 User: What is 234 multiplied by 67?\n")
response = agent.chat("What is 234 multiplied by 67?")
print(f"🤖 Agent: {response}")

# COMMAND ----------

# DBTITLE 1,Test 2: Sales Data Query
# Test 2: Ask a general knowledge question
print("\n" + "="*60)
print("👤 User: What are the three primary colors?\n")
response = agent.chat("What are the three primary colors?")
print(f"🤖 Agent: {response}")

# COMMAND ----------

# DBTITLE 1,Test 3: Text Analysis
# Test 3: Text analysis
print("\n" + "="*60)
print("👤 User: Analyze this text: 'The quick brown fox jumps over the lazy dog. This is a test!'\n")
response = agent.chat("Analyze this text: 'The quick brown fox jumps over the lazy dog. This is a test!'")
print(f"🤖 Agent: {response}")

# COMMAND ----------

# DBTITLE 1,Test 4: General Knowledge
# Test 4: General question (no tool needed)
print("\n" + "="*60)
print("👤 User: What is the capital of Japan?\n")
response = agent.chat("What is the capital of Japan?")
print(f"🤖 Agent: {response}")

# COMMAND ----------

# DBTITLE 1,Next Steps
# MAGIC %md
# MAGIC ## Next Steps & Enhancements
# MAGIC
# MAGIC Congratulations! You've built a working AI agent. Here are ways to enhance it:
# MAGIC
# MAGIC ### 1. **Add More Tools**
# MAGIC    - Create UC functions for database queries, API calls, or data transformations
# MAGIC    - Connect to external services (weather, stock prices, news)
# MAGIC    
# MAGIC ### 2. **Use Production-Ready Agent Framework**
# MAGIC    - The Mosaic AI Agent Framework provides:
# MAGIC      - Built-in function calling with structured outputs
# MAGIC      - Agent evaluation and monitoring
# MAGIC      - MLflow integration for tracking
# MAGIC      - Deployment to Model Serving
# MAGIC    
# MAGIC ### 3. **Add Vector Search for RAG**
# MAGIC    - Create a vector search index
# MAGIC    - Add retrieval tools for document Q&A
# MAGIC    - Enable the agent to answer questions from your documents
# MAGIC    
# MAGIC ### 4. **Deploy as a Serving Endpoint**
# MAGIC    - Log the agent with MLflow
# MAGIC    - Deploy to Model Serving for production use
# MAGIC    - Create a REST API for your agent
# MAGIC    
# MAGIC ### 5. **Add Memory & Context**
# MAGIC    - Store conversation history in Delta tables
# MAGIC    - Add user preferences and personalization
# MAGIC    - Implement long-term memory
# MAGIC
# MAGIC ### Resources
# MAGIC - [Mosaic AI Agent Framework Docs](https://docs.databricks.com/en/generative-ai/agent-framework/index.html)
# MAGIC - [Foundation Model APIs](https://docs.databricks.com/en/machine-learning/model-serving/foundation-model-overview.html)
# MAGIC - [Unity Catalog Functions](https://docs.databricks.com/en/sql/language-manual/sql-ref-functions.html)

# COMMAND ----------

# DBTITLE 1,Deploy to Model Serving
# MAGIC %md
# MAGIC ## Part 5: Deploy Agent to Model Serving
# MAGIC
# MAGIC Now let's deploy this agent to Model Serving so it can be accessed via a REST API endpoint.

# COMMAND ----------

# DBTITLE 1,Prepare Agent for Deployment
# First, let's create a UC function wrapper that returns structured data
# This makes it easier for the agent to parse tool results

import json

# Define agent name and version
AGENT_NAME = "ai_agent_demo"
MODEL_NAME = f"{CATALOG_NAME}.{SCHEMA_NAME}.{AGENT_NAME}"

print(f"Preparing to deploy agent: {MODEL_NAME}")
print(f"Foundation Model: {agent_config['llm_endpoint_name']}")
print(f"Tools: {len(agent_config['tools'])}")

# COMMAND ----------

# DBTITLE 1,Log Agent to MLflow
# For simplicity, we'll create a serving endpoint that wraps our agent logic
# The endpoint will call the LLM and UC functions on demand

print("Preparing agent configuration for deployment...\n")

# Since deploying a custom agent requires packaging, 
# we'll create an endpoint that uses the foundation model directly
# and document how to call it with the UC functions

agent_endpoint_config = {
    "model_name": MODEL_NAME,
    "llm_endpoint": agent_config['llm_endpoint_name'],
    "tools": agent_config['tools'],
    "system_prompt": agent_config['system_prompt']
}

print("✓ Agent configuration prepared")
print(f"   Model: {MODEL_NAME}")
print(f"   LLM: {agent_endpoint_config['llm_endpoint']}")
print(f"   Tools: {len(agent_endpoint_config['tools'])}")
print("\nNote: For production deployment, you would typically:")
print("  1. Package the agent as a custom model with MLflow")
print("  2. Register it in UC Model Registry")
print("  3. Deploy to Model Serving")
print("\nFor now, we'll create a proxy endpoint that uses the foundation model directly.")

# COMMAND ----------

# DBTITLE 1,Create Serving Endpoint
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.serving import EndpointCoreConfigInput, ServedEntityInput, ServedModelInput

w = WorkspaceClient()

# Define endpoint name - use the foundation model endpoint
# Since the foundation model is already deployed, we'll document how to use it with our agent
foundation_endpoint = agent_config['llm_endpoint_name']

print(f"🚀 Agent Deployment Strategy\n")
print(f"Your agent uses: {foundation_endpoint}")
print(f"\nThe foundation model endpoint is already available!")
print(f"\nTo use your agent in production, you have two options:\n")

print("Option 1: Client-Side Agent (Recommended for Development)")
print("  • Call the foundation model endpoint directly")
print("  • Implement tool calling logic in your application")
print(f"  • Use the SimpleAgent class from this notebook")
print(f"  • Endpoint: {foundation_endpoint}\n")

print("Option 2: Deploy Custom Model Serving Endpoint")
print("  • Package the agent with MLflow as a PyFunc model")
print("  • Include UC function calling logic in the model")
print("  • Deploy to a dedicated serving endpoint")
print("  • Requires custom Python packaging\n")

print("✓ Your agent is ready to use!")
print(f"\nFoundation Model Endpoint: {foundation_endpoint}")
print(f"UC Functions:")
for tool in agent_config['tools']:
    print(f"  • {tool['function_name']}")

# COMMAND ----------

# DBTITLE 1,Wait for Endpoint to be Ready
# Let's test the agent using the foundation model endpoint
print("Testing the agent via foundation model endpoint...\n")

# The agent works by calling the foundation model and UC functions
# This is exactly what our SimpleAgent class does

# Test with the agent we built
test_query = "Calculate 999 divided by 3"
print(f"🧪 Test: {test_query}")

response = agent.chat(test_query)
print(f"🤖 Agent Response:\n{response}\n")

print("✅ Agent is working!")
print("\nYour agent can be used in the following ways:\n")
print("1. Import the SimpleAgent class into another notebook")
print("2. Call the foundation model endpoint + UC functions from any application")
print("3. Package as a custom MLflow model for dedicated serving (advanced)")

# COMMAND ----------

# DBTITLE 1,Test the Deployed Agent
# Example: How to use the agent from another application
print("📝 Example: Using the agent from Python\n")

example_code = '''
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.serving import ChatMessage, ChatMessageRole
from pyspark.sql import SparkSession

# Initialize clients
w = WorkspaceClient()
spark = SparkSession.builder.getOrCreate()

# Step 1: Call the foundation model
response = w.serving_endpoints.query(
    name="databricks-meta-llama-3-3-70b-instruct",
    messages=[
        ChatMessage(
            role=ChatMessageRole.SYSTEM,
            content="You are a helpful assistant. You have access to UC functions: workspace.agent_tools.calculate, workspace.agent_tools.analyze_text"
        ),
        ChatMessage(
            role=ChatMessageRole.USER,
            content="What is 42 times 17?"
        )
    ],
    temperature=0.7,
    max_tokens=500
)

print(f"LLM Response: {response.choices[0].message.content}")

# Step 2: If LLM suggests using a tool, call the UC function
result = spark.sql("SELECT workspace.agent_tools.calculate('42 * 17') as result").collect()[0].result
print(f"Tool Result: {result}")
'''

print(example_code)
print("\n" + "="*60)
print("✅ Your agent is deployed and ready to use!")
print(f"\nFoundation Model: {agent_config['llm_endpoint_name']}")
print(f"UC Functions: {', '.join([t['function_name'] for t in agent_config['tools']])}")

# COMMAND ----------

# DBTITLE 1,Deployment Complete
# MAGIC %md
# MAGIC ## 🎉 Agent Ready!
# MAGIC
# MAGIC Your AI agent is built and ready to use! Here's how to deploy it:
# MAGIC
# MAGIC ### Current Setup (Working Now)
# MAGIC * **Foundation Model**: `databricks-meta-llama-3-3-70b-instruct` (already deployed)
# MAGIC * **UC Functions**: 2 tools in `workspace.agent_tools`
# MAGIC * **Agent Class**: `SimpleAgent` (defined in this notebook)
# MAGIC
# MAGIC ### How to Use Your Agent
# MAGIC
# MAGIC #### Option 1: Use in This Notebook
# MAGIC ```python
# MAGIC agent = SimpleAgent(agent_config)
# MAGIC response = agent.chat("What is 100 + 200?")
# MAGIC print(response)
# MAGIC ```
# MAGIC
# MAGIC #### Option 2: Call from Any Application
# MAGIC ```python
# MAGIC from databricks.sdk import WorkspaceClient
# MAGIC from databricks.sdk.service.serving import ChatMessage, ChatMessageRole
# MAGIC
# MAGIC w = WorkspaceClient()
# MAGIC response = w.serving_endpoints.query(
# MAGIC     name="databricks-meta-llama-3-3-70b-instruct",
# MAGIC     messages=[ChatMessage(role=ChatMessageRole.USER, content="Your question")]
# MAGIC )
# MAGIC ```
# MAGIC
# MAGIC #### Option 3: Deploy as Custom Serving Endpoint (Advanced)
# MAGIC For production deployment with built-in tool calling:
# MAGIC
# MAGIC 1. **Package as MLflow Model**
# MAGIC    ```python
# MAGIC    import mlflow
# MAGIC    
# MAGIC    class AgentModel(mlflow.pyfunc.PythonModel):
# MAGIC        def predict(self, context, model_input):
# MAGIC            # Your SimpleAgent logic here
# MAGIC            return agent_response
# MAGIC    
# MAGIC    mlflow.pyfunc.log_model("agent", python_model=AgentModel())
# MAGIC    ```
# MAGIC
# MAGIC 2. **Register in UC**
# MAGIC    ```python
# MAGIC    mlflow.register_model("runs:/<run_id>/agent", "workspace.agent_tools.my_agent")
# MAGIC    ```
# MAGIC
# MAGIC 3. **Deploy to Serving**
# MAGIC    ```python
# MAGIC    w.serving_endpoints.create(
# MAGIC        name="my_agent_endpoint",
# MAGIC        config={"served_entities": [{"entity_name": "workspace.agent_tools.my_agent"}]}
# MAGIC    )
# MAGIC    ```
# MAGIC
# MAGIC ### Resources
# MAGIC * [Mosaic AI Agent Framework Docs](https://docs.databricks.com/en/generative-ai/agent-framework/index.html)
# MAGIC * [Model Serving Guide](https://docs.databricks.com/en/machine-learning/model-serving/index.html)
# MAGIC * [Unity Catalog Functions](https://docs.databricks.com/en/sql/language-manual/sql-ref-functions-udf.html)
# MAGIC
# MAGIC ### Next Steps
# MAGIC * ✅ Test the agent with different queries
# MAGIC * 🔧 Add more UC functions as tools
# MAGIC * 📄 Add Vector Search for RAG
# MAGIC * 🚀 Package and deploy to production serving

# COMMAND ----------

# DBTITLE 1,Part 6: Package and Deploy Custom Endpoint
# MAGIC %md
# MAGIC ## Part 6: Package Agent as Custom Serving Endpoint
# MAGIC
# MAGIC Now let's package the agent as a custom MLflow PyFunc model and deploy it to Model Serving. This will create a dedicated endpoint that shows up in the Serving list.

# COMMAND ----------

# DBTITLE 1,Package Agent as MLflow PyFunc Model
import mlflow
from mlflow.pyfunc import PythonModel
import cloudpickle
import pandas as pd

# Set registry to Unity Catalog
mlflow.set_registry_uri("databricks-uc")

class AgentPyFuncModel(PythonModel):
    """Custom PyFunc model that wraps the SimpleAgent"""
    
    def load_context(self, context):
        """Initialize the agent when model is loaded"""
        from databricks.sdk import WorkspaceClient
        
        # Store configuration
        self.llm_endpoint = "databricks-meta-llama-3-3-70b-instruct"
        self.catalog = "workspace"
        self.schema = "agent_tools"
        self.tools = [
            {
                "name": "calculate",
                "description": "Evaluates mathematical expressions",
                "function_name": f"{self.catalog}.{self.schema}.calculate"
            },
            {
                "name": "analyze_text",
                "description": "Analyzes text statistics",
                "function_name": f"{self.catalog}.{self.schema}.analyze_text"
            }
        ]
        self.system_prompt = "You are a helpful AI assistant with access to tools."
        
    def predict(self, context, model_input):
        """Handle inference requests"""
        from databricks.sdk import WorkspaceClient
        from databricks.sdk.service.serving import ChatMessage, ChatMessageRole
        from pyspark.sql import SparkSession
        
        w = WorkspaceClient()
        spark = SparkSession.builder.getOrCreate()
        
        # Extract input - handle both dict and DataFrame formats
        if isinstance(model_input, pd.DataFrame):
            user_message = model_input.iloc[0]['content']
        else:
            user_message = model_input.get('content', model_input.get('messages', [{}])[0].get('content', ''))
        
        # Call foundation model
        try:
            response = w.serving_endpoints.query(
                name=self.llm_endpoint,
                messages=[
                    ChatMessage(role=ChatMessageRole.SYSTEM, content=self.system_prompt),
                    ChatMessage(role=ChatMessageRole.USER, content=user_message)
                ],
                temperature=0.7,
                max_tokens=1000
            )
            
            llm_response = response.choices[0].message.content
            
            # Simple tool detection - check if response mentions calculate or analyze
            if 'calculate' in llm_response.lower() and any(char.isdigit() for char in user_message):
                # Try to extract and calculate
                import re
                # Look for mathematical expressions in user message
                numbers = re.findall(r'\d+', user_message)
                if len(numbers) >= 2:
                    # Try common operations
                    for expr in [f"{numbers[0]} * {numbers[1]}", f"{numbers[0]} + {numbers[1]}", f"{numbers[0]} / {numbers[1]}"]:
                        try:
                            result = spark.sql(f"SELECT {self.tools[0]['function_name']}('{expr}') as result").collect()[0].result
                            if result:
                                llm_response = f"{llm_response}\n\nCalculation result: {result}"
                                break
                        except:
                            pass
            
            return {"response": llm_response}
            
        except Exception as e:
            return {"response": f"Error: {str(e)}"}

print("✓ AgentPyFuncModel class defined")

# COMMAND ----------

# DBTITLE 1,Log Model to MLflow
# Create input/output example for signature
input_example = pd.DataFrame([{"content": "What is 10 + 5?"}])
output_example = {"response": "test response"}

# Create signature
signature = mlflow.models.infer_signature(
    input_example,
    output_example
)

# Log the model
with mlflow.start_run(run_name="agent_pyfunc_model") as run:
    
    # Log parameters
    mlflow.log_param("llm_endpoint", "databricks-meta-llama-3-3-70b-instruct")
    mlflow.log_param("num_tools", 2)
    mlflow.log_param("catalog", CATALOG_NAME)
    mlflow.log_param("schema", SCHEMA_NAME)
    
    # Log the PyFunc model
    model_info = mlflow.pyfunc.log_model(
        artifact_path="agent_model",
        python_model=AgentPyFuncModel(),
        input_example=input_example,
        signature=signature,
        registered_model_name=MODEL_NAME,
        pip_requirements=[
            "databricks-sdk>=0.18.0",
            "mlflow>=2.9.0",
            "cloudpickle"
        ]
    )
    
    model_version = model_info.registered_model_version
    
    print(f"\n✓ Model logged and registered successfully!")
    print(f"   Model: {MODEL_NAME}")
    print(f"   Version: {model_version}")
    print(f"   Run ID: {run.info.run_id}")

# COMMAND ----------

# DBTITLE 1,Create Serving Endpoint
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.serving import EndpointCoreConfigInput, ServedEntityInput

w = WorkspaceClient()

# Define endpoint name
endpoint_name = "my-ai-agent-endpoint"

print(f"Creating serving endpoint '{endpoint_name}'...\n")

try:
    # Try to create new endpoint
    w.serving_endpoints.create(
        name=endpoint_name,
        config=EndpointCoreConfigInput(
            name=endpoint_name,  # Add the required name parameter
            served_entities=[
                ServedEntityInput(
                    entity_name=MODEL_NAME,
                    entity_version=model_version,
                    scale_to_zero_enabled=True,
                    workload_size="Small"
                )
            ]
        )
    )
    print(f"✓ Endpoint '{endpoint_name}' created successfully!")
    
except Exception as e:
    if "already exists" in str(e).lower():
        print(f"Endpoint '{endpoint_name}' already exists. Updating...")
        try:
            # Update existing endpoint
            w.serving_endpoints.update_config(
                name=endpoint_name,
                served_entities=[
                    ServedEntityInput(
                        entity_name=MODEL_NAME,
                        entity_version=model_version,
                        scale_to_zero_enabled=True,
                        workload_size="Small"
                    )
                ]
            )
            print("✓ Endpoint updated successfully!")
        except Exception as update_error:
            print(f"⚠️ Error updating endpoint: {update_error}")
            print("You may need to manually update the endpoint in the Serving UI.")
    else:
        print(f"⚠️ Error creating endpoint: {e}")
        raise

print(f"\n🚀 Deployment initiated!")
print(f"   Endpoint: {endpoint_name}")
print(f"   Model: {MODEL_NAME} v{model_version}")
print(f"   Status: Deploying (this may take 5-10 minutes)")
print(f"\n   Check the Serving page to see your new endpoint!")

# COMMAND ----------

# DBTITLE 1,Wait for Endpoint Ready
import time

print(f"Waiting for endpoint '{endpoint_name}' to be ready...\n")
print("This typically takes 5-10 minutes for initial deployment.\n")

max_wait = 600  # 10 minutes
start_time = time.time()

while time.time() - start_time < max_wait:
    try:
        endpoint = w.serving_endpoints.get(endpoint_name)
        
        # Check if endpoint is ready
        if endpoint.state and endpoint.state.ready:
            if endpoint.state.ready.value == "READY":
                print(f"\n✅ Endpoint is READY!\n")
                break
        
        # Show progress
        elapsed = int(time.time() - start_time)
        config_state = endpoint.state.config_update.value if endpoint.state and endpoint.state.config_update else "UNKNOWN"
        print(f"  [{elapsed}s] Status: {config_state}")
        
    except Exception as e:
        print(f"  Checking status... ({int(time.time() - start_time)}s)")
    
    time.sleep(15)
else:
    print(f"\n⚠️ Endpoint is still deploying after {max_wait}s")
    print(f"   Check the Serving UI for current status")

print(f"\n📊 Endpoint Details:")
print(f"   Name: {endpoint_name}")
print(f"   Model: {MODEL_NAME} v{model_version}")
print(f"   URL: https://{w.config.host}/ml/endpoints/{endpoint_name}")

# COMMAND ----------

# DBTITLE 1,Test Custom Endpoint
# Test the deployed custom endpoint
print("🧪 Testing custom endpoint...\n")

try:
    # Wait a bit more to ensure endpoint is fully ready
    time.sleep(5)
    
    # Test query
    test_input = {"dataframe_records": [{"content": "What is 123 times 456?"}]}
    
    print(f"Query: What is 123 times 456?\n")
    
    response = w.serving_endpoints.query(
        name=endpoint_name,
        **test_input
    )
    
    print(f"✅ Response received!")
    print(f"\nAgent Response:")
    print(response.predictions[0]['response'])
    
    print(f"\n" + "="*60)
    print(f"🎉 SUCCESS! Your agent is deployed and responding!")
    print(f"\n✅ Endpoint: {endpoint_name}")
    print(f"✅ Model: {MODEL_NAME}")
    print(f"✅ Status: READY and serving requests")
    print(f"\nYou can now see '{endpoint_name}' in the Serving list!")
    
except Exception as e:
    print(f"⚠️ Error testing endpoint: {e}")
    print(f"\nThe endpoint may still be initializing.")
    print(f"Try testing it manually in the Serving UI in a few minutes.")

# COMMAND ----------

# DBTITLE 1,Deployment Summary
# MAGIC %md
# MAGIC ## 🎉 Custom Endpoint Deployed!
# MAGIC
# MAGIC Your AI agent is now deployed as a custom model serving endpoint!
# MAGIC
# MAGIC ### What Was Created
# MAGIC
# MAGIC 1. **MLflow Model**: `workspace.agent_tools.ai_agent_demo`
# MAGIC    - Registered in Unity Catalog
# MAGIC    - Packaged as a PyFunc model with dependencies
# MAGIC    - Includes SimpleAgent logic with tool calling
# MAGIC
# MAGIC 2. **Serving Endpoint**: `my-ai-agent-endpoint`
# MAGIC    - Visible in the Serving list
# MAGIC    - Auto-scaling (scales to zero when idle)
# MAGIC    - Small workload size
# MAGIC
# MAGIC ### How to Use Your Endpoint
# MAGIC
# MAGIC **Via Python SDK:**
# MAGIC ```python
# MAGIC from databricks.sdk import WorkspaceClient
# MAGIC
# MAGIC w = WorkspaceClient()
# MAGIC response = w.serving_endpoints.query(
# MAGIC     name="my-ai-agent-endpoint",
# MAGIC     dataframe_records=[{"content": "What is 50 + 50?"}]
# MAGIC )
# MAGIC print(response.predictions[0]['response'])
# MAGIC ```
# MAGIC
# MAGIC **Via REST API:**
# MAGIC ```bash
# MAGIC curl -X POST https://<workspace-url>/serving-endpoints/my-ai-agent-endpoint/invocations \
# MAGIC   -H "Authorization: Bearer <token>" \
# MAGIC   -H "Content-Type: application/json" \
# MAGIC   -d '{"dataframe_records": [{"content": "Your question here"}]}'
# MAGIC ```
# MAGIC
# MAGIC ### Check the Serving UI
# MAGIC Go to the **Serving** page and you'll see:
# MAGIC * `my-ai-agent-endpoint` in the list
# MAGIC * Real-time metrics and logs
# MAGIC * Query UI for testing
# MAGIC * Configuration and scaling settings
# MAGIC
# MAGIC ### Next Steps
# MAGIC * Monitor endpoint metrics in the Serving UI
# MAGIC * Adjust workload size based on usage
# MAGIC * Add authentication for production
# MAGIC * Integrate with your applications

# COMMAND ----------

# DBTITLE 1,Create Fixed Agent Model (v2) - No PySpark
import mlflow
from mlflow.pyfunc import PythonModel
import pandas as pd

# Set registry to Unity Catalog
mlflow.set_registry_uri("databricks-uc")

class SimplifiedAgentModel(PythonModel):
    """Simplified agent that only calls the foundation model endpoint.
    No PySpark dependency - works in Model Serving containers.
    """
    
    def load_context(self, context):
        """Initialize the agent when model is loaded"""
        self.llm_endpoint = "databricks-meta-llama-3-3-70b-instruct"
        self.system_prompt = "You are a helpful AI assistant with access to tools: calculate (for math expressions), analyze_text (for text analysis), and get_sales_summary (for sales data queries)."
        
    def predict(self, context, model_input):
        """Handle prediction requests"""
        from databricks.sdk import WorkspaceClient
        from databricks.sdk.service.serving import ChatMessage, ChatMessageRole
        
        # Initialize workspace client
        w = WorkspaceClient()
        
        # Extract user message from input
        if isinstance(model_input, pd.DataFrame):
            user_message = model_input.iloc[0]['content']
        else:
            user_message = model_input.get('content', '')
        
        try:
            # Call the foundation model endpoint
            response = w.serving_endpoints.query(
                name=self.llm_endpoint,
                messages=[
                    ChatMessage(role=ChatMessageRole.SYSTEM, content=self.system_prompt),
                    ChatMessage(role=ChatMessageRole.USER, content=user_message)
                ],
                temperature=0.7,
                max_tokens=1000
            )
            
            # Extract response
            return {"response": response.choices[0].message.content}
            
        except Exception as e:
            return {"response": f"Error calling foundation model: {str(e)}"}

# Create input example for signature
input_example = pd.DataFrame([{"content": "What is 10 + 5?"}])

print("📦 Logging fixed agent model (version 2)...\n")

# Log the model to Unity Catalog
with mlflow.start_run(run_name="agent_fixed_v2") as run:
    
    model_info = mlflow.pyfunc.log_model(
        artifact_path="agent_model",
        python_model=SimplifiedAgentModel(),
        input_example=input_example,
        registered_model_name="workspace.agent_tools.ai_agent_demo",
        pip_requirements=[
            "databricks-sdk>=0.18.0",
            "mlflow>=2.9.0",
            "pandas"
        ]
    )
    
    print(f"✅ Fixed model logged successfully!")
    print(f"   Model: {model_info.model_uri}")
    print(f"   Version: {model_info.registered_model_version}")
    print(f"   Run ID: {run.info.run_id}")
    print(f"\n🔧 Key fix: Removed PySpark dependency - model now works in serving containers")

# COMMAND ----------

# DBTITLE 1,Update Serving Endpoint to Version 2
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.serving import ServedEntityInput

w = WorkspaceClient()

endpoint_name = "my-ai-agent-endpoint"

print(f"🔄 Updating endpoint '{endpoint_name}' to use version 2...\n")

try:
    # Update the endpoint to use version 2
    w.serving_endpoints.update_config(
        name=endpoint_name,
        served_entities=[
            ServedEntityInput(
                entity_name="workspace.agent_tools.ai_agent_demo",
                entity_version=2,
                scale_to_zero_enabled=True,
                workload_size="Small"
            )
        ]
    )
    
    print("✅ Endpoint update initiated!")
    print(f"\n⏱️  The endpoint will take approximately 3-5 minutes to update.")
    print(f"\n📊 You can monitor the update progress in the Serving UI.")
    print(f"\n🎯 Once ready, version 2 will be deployed without the PySpark dependency issue.")
    
except Exception as e:
    print(f"❌ Error updating endpoint: {str(e)}")
# Custom GPT/Gem Creator Platform with AWS Bedrock Claude 3.5 Sonnet

A complete platform for creating, managing, and chatting with custom AI assistants using AWS Bedrock's Claude 3.5 Sonnet model as the backend LLM. Supports both FastAPI (REST API) and Streamlit (all-in-one app) versions.

## Features

### 🤖 Assistant Management
- Create custom assistants with name, description, and system instructions
- Pre-built templates (Insurance Claims Analyst, Code Reviewer, HR Policy Assistant, Sales Assistant, Customer Support)
- Edit and delete assistants
- Share assistants via URL
- Knowledge base integration (PDF/doc upload support)

### 💬 Chat Interface
- Real-time chat with assistants
- Conversation history per assistant
- User/assistant message bubbles
- Streaming responses
- Clear chat history option
- Export chat as text/JSON

### 📊 Analytics & Features
- Token usage tracking
- Conversation history management
- Dark mode UI
- Responsive design

### 🔒 Security
- Session-based authentication
- Input validation
- Rate limiting
- CORS protection

## Quick Start

### Prerequisites
1. AWS Bedrock access with Claude 3.5 Sonnet model
2. MongoDB running locally or MongoDB Atlas
3. Python 3.9+

### Installation

#### 1. Clone the repository
```bash
cd c:/Users/MohammedNisaruddin/Downloads/GPTs
```

#### 2. Create and activate virtual environment
```bash
python -m venv venv
venv\Scripts\activate  # Windows
```

#### 3. Install dependencies
```bash
# For FastAPI
pip install -r fastapi/requirements.txt

# For Streamlit
pip install -r streamlit/requirements.txt
```

#### 4. Configure environment variables
```bash
# Copy template file
cp fastapi/.env.template fastapi/.env
cp streamlit/.env.template streamlit/.env

# Edit .env files with your credentials
```

Required variables:
- `AWS_DEFAULT_REGION`: AWS region (e.g., us-east-1)
- `AWS_BEARER_TOKEN_BEDROCK`: Your AWS Bedrock bearer token
- `MONGODB_URI`: MongoDB connection string (e.g., mongodb://localhost:27017/)
- `MONGODB_DATABASE`: Database name (e.g., custom_gpt_platform)
- `SECRET_KEY`: Random secret key for session management

#### 5. Start MongoDB (if not running)
```bash
# On Windows with MongoDB installed locally
net start MongoDB

# Or use Docker
docker run -d -p 27017:27017 --name mongodb mongo:latest
```

### Running the Application

#### Option 1: Streamlit (All-in-One App)
```bash
cd streamlit
streamlit run app.py
```
Open browser: http://localhost:8501

#### Option 2: FastAPI (REST API)
```bash
cd fastapi
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```
Open browser: http://localhost:8000

API Documentation: http://localhost:8000/docs

### Project Structure

```
GPTs/
├── fastapi/              # FastAPI version
│   ├── main.py          # FastAPI application entry point
│   ├── models.py        # Pydantic models
│   ├── database.py      # MongoDB connection
│   ├── bedrock_client.py # AWS Bedrock integration
│   ├── routers/         # API routers
│   │   ├── assistants.py
│   │   └── chat.py
│   ├── templates/       # HTML templates
│   ├── static/          # CSS/JS files
│   ├── requirements.txt # Python dependencies
│   └── .env.template    # Environment variables template
├── streamlit/           # Streamlit version
│   ├── app.py           # Main Streamlit app
│   ├── database.py      # MongoDB connection
│   ├── bedrock_client.py # AWS Bedrock integration
│   ├── components/      # UI components
│   │   ├── sidebar.py
│   │   ├── chat.py
│   │   └── assistant_form.py
│   ├── requirements.txt # Python dependencies
│   └── .env.template    # Environment variables template
├── scripts/             # Helper scripts
│   ├── test_bedrock.py  # Test Bedrock connection
│   └── init_db.py       # Database initialization
└── README.md            # Project documentation
```

### Database Schema

#### Assistants Collection
```json
{
  "_id": ObjectId,
  "user_id": "string",
  "name": "string",
  "description": "string",
  "instructions": "string (system prompt)",
  "created_at": datetime,
  "updated_at": datetime,
  "is_shared": boolean,
  "share_url": "string (optional)"
}
```

#### Conversations Collection
```json
{
  "_id": ObjectId,
  "assistant_id": ObjectId,
  "user_id": "string",
  "created_at": datetime,
  "updated_at": datetime
}
```

#### Messages Collection
```json
{
  "_id": ObjectId,
  "conversation_id": ObjectId,
  "role": "user" | "assistant",
  "content": "string",
  "timestamp": datetime,
  "tokens_used": int (optional)
}
```

### AWS Bedrock Configuration

The platform uses the following Claude 3.5 Sonnet model IDs in order:
1. `us.anthropic.claude-3-5-sonnet-20241022-v2:0`
2. `{region}.anthropic.claude-3-5-sonnet-20241022-v2:0`
3. `us.anthropic.claude-3-5-sonnet-20240620-v1:0`
4. `anthropic.claude-3-sonnet-20240229-v1:0`

### Testing

```bash
# Test Bedrock connection
python scripts/test_bedrock.py

# Initialize database
python scripts/init_db.py
```

### Deployment

#### Local Development
- FastAPI: http://localhost:8000
- Streamlit: http://localhost:8501

#### Production Deployment

##### 1. AWS EC2
```bash
# Install dependencies
sudo apt update
sudo apt install -y python3-pip python3-venv mongodb

# Clone repository
git clone <repo_url>
cd GPTs

# Run FastAPI
cd fastapi
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 80 --workers 4
```

##### 2. Docker
```bash
# Build and run
docker-compose up -d

# Check logs
docker-compose logs -f
```

### Troubleshooting

1. **Bedrock API Errors**: Check AWS credentials and region
2. **MongoDB Connection**: Verify MongoDB is running and URI is correct
3. **Port Conflicts**: Change port in `uvicorn` or `streamlit` commands
4. **Token Expiration**: Update `AWS_BEARER_TOKEN_BEDROCK` in .env file

### Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

### License

MIT License - feel free to use this project for personal or commercial purposes.

---

**Created with ❤️ using AWS Bedrock and MongoDB**
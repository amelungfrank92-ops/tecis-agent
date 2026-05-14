# Tecis WhatsApp Agent

A comprehensive WhatsApp customer service bot powered by Claude AI that delivers intelligent, context-aware responses about insurance products through Twilio's WhatsApp Business API.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Knowledge Base Categories](#knowledge-base-categories)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Local Development](#local-development)
- [Deployment](#deployment)
- [API Reference](#api-reference)
- [Knowledge Base Management](#knowledge-base-management)
- [Bestandskunden Setup](#bestandskunden-setup)
- [Troubleshooting](#troubleshooting)
- [Cost Overview](#cost-overview)
- [Contact & Support](#contact--support)

## Overview

The Tecis WhatsApp Agent is a production-grade conversational AI system designed for Tecis insurance company. It leverages Claude's advanced language capabilities to provide accurate, helpful responses to customer inquiries about various insurance products via WhatsApp.

The system integrates:
- **Claude AI** (via Anthropic API) for intelligent conversation and knowledge base retrieval
- **Twilio WhatsApp Business API** for secure customer messaging
- **Knowledge Base** (organized by insurance categories) for domain-specific information
- **Customer Filtering** to ensure only approved Bestandskunden can access the service
- **Task Management** system for escalations and follow-ups
- **Flask REST API** for webhook handling and admin operations

## Features

### Core Capabilities
- **Intelligent RAG (Retrieval Augmented Generation)** - Claude retrieves relevant knowledge base articles and generates contextual responses
- **Multi-Language Support** - Handles German and English customer inquiries
- **Customer Whitelisting** - Restricts access to approved Bestandskunden customers
- **Conversation Memory** - Maintains context across multi-turn conversations
- **Error Handling** - Graceful fallbacks with human escalation capability
- **Health Monitoring** - Built-in health check endpoints for deployment monitoring
- **Task Management** - Creates, tracks, and manages customer service tasks

### Product Coverage
- Investment products (Geldanlage)
- Retirement planning (Altersvorsorge)
- Health insurance (Krankenversicherung)
- Property & casualty insurance (Sachversicherung)
- Statutory pension insurance (Rentenversicherung)

## Knowledge Base Categories

The knowledge base is organized into five main insurance categories:

```
kb/
├── altersvorsorge/          # Retirement & pension planning
│   ├── basics.md
│   └── products.md
├── krankenversicherung/     # Health insurance
│   ├── coverage.md
│   └── claims.md
├── rentenversicherung/      # Statutory pension insurance
│   ├── contributions.md
│   └── benefits.md
├── sachversicherung/        # Property & casualty insurance
│   ├── home.md
│   └── liability.md
└── investment/              # Investment products
    ├── funds.md
    └── strategies.md
```

Each category contains Markdown files with structured product information, FAQs, and policy details. The Claude agent performs semantic search across these files to find relevant information for customer queries.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    WhatsApp / Customer                          │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
                  ┌──────────────────────┐
                  │  Twilio WhatsApp API │
                  │   (Webhook Handler)  │
                  └──────────┬───────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Flask Application                            │
│                      (agent/main.py)                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌────────────────────────────────────────────────────────┐   │
│  │           Request Handlers & Middleware                 │   │
│  │  • /webhook (POST) - Twilio message webhook           │   │
│  │  • /health (GET) - Health check endpoint              │   │
│  │  • /tasks/* (GET/POST) - Task management              │   │
│  │  • /bestandskunden/* - Customer management            │   │
│  └────────────────────────────────────────────────────────┘   │
│                                                                 │
│  ┌────────────────────────────────────────────────────────┐   │
│  │           Customer Filter Module                       │   │
│  │  • Validates Bestandskunden whitelist                 │   │
│  │  • Manages customer access control                    │   │
│  └────────────────────────────────────────────────────────┘   │
│                                                                 │
│  ┌────────────────────────────────────────────────────────┐   │
│  │           Claude RAG Agent                             │   │
│  │  • Semantic search in knowledge base                  │   │
│  │  • Conversation context management                   │   │
│  │  • Response generation with citations                │   │
│  └────────────────────────────────────────────────────────┘   │
│                                                                 │
│  ┌────────────────────────────────────────────────────────┐   │
│  │           Knowledge Base                               │   │
│  │  • Semantic indexing & retrieval                      │   │
│  │  • Multi-category organization                       │   │
│  │  • Dynamic content loading                           │   │
│  └────────────────────────────────────────────────────────┘   │
│                                                                 │
│  ┌────────────────────────────────────────────────────────┐   │
│  │           Task Manager                                 │   │
│  │  • Creates escalation tasks                           │   │
│  │  • Tracks follow-ups                                  │   │
│  │  • JSON file storage                                  │   │
│  └────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
                             │
                ┌────────────┴────────────┐
                ▼                         ▼
      ┌──────────────────┐     ┌──────────────────┐
      │ Anthropic Claude │     │  JSON Data Store │
      │      API         │     │  (Tasks, Logs)   │
      └──────────────────┘     └──────────────────┘
```

## Prerequisites

- **Python 3.9+**
- **Docker** (for containerized deployment)
- **Twilio Account** with WhatsApp Business API enabled
- **Anthropic API Key** (Claude API access)
- **Git** (for deployment with Railway)

### API Keys Required

1. **Anthropic API Key** - [Get from console.anthropic.com](https://console.anthropic.com)
2. **Twilio Credentials**:
   - Account SID
   - Auth Token
   - WhatsApp Business Phone Number (format: `whatsapp:+<number>`)
3. **Twilio Webhook URL** - Your app's public URL + `/webhook`

## Installation

### 1. Clone Repository

```bash
git clone https://github.com/tecis/whatsapp-agent.git
cd tecis-agent
```

### 2. Create Virtual Environment

```bash
python3.9 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` and fill in your credentials:

```bash
# Claude API Configuration
CLAUDE_API_KEY=sk-ant-your-api-key-here

# Twilio WhatsApp Configuration
TWILIO_ACCOUNT_SID=AC...
TWILIO_AUTH_TOKEN=your-token-here
TWILIO_WHATSAPP_FROM=whatsapp:+14155552671

# Flask Configuration
FLASK_ENV=development
FLASK_PORT=5000

# Task Storage Configuration
TASK_STORAGE=json
TASK_FILE_PATH=./data/tasks.json

# Customer Whitelist Configuration
CUSTOMER_WHITELIST_FILE=./data/bestandskunden.json

# Knowledge Base Path
KB_PATH=./kb
```

**⚠️ Security Note**: Never commit `.env` files to version control. The `.gitignore` file automatically excludes them.

## Configuration

### Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `CLAUDE_API_KEY` | Yes | - | Anthropic API key for Claude access |
| `TWILIO_ACCOUNT_SID` | Yes | - | Twilio account identifier |
| `TWILIO_AUTH_TOKEN` | Yes | - | Twilio authentication token |
| `TWILIO_WHATSAPP_FROM` | Yes | - | WhatsApp Business number (e.g., `whatsapp:+1234567890`) |
| `FLASK_ENV` | No | development | `development` or `production` |
| `FLASK_PORT` | No | 5000 | Port for Flask server |
| `TASK_STORAGE` | No | json | Storage backend for tasks |
| `TASK_FILE_PATH` | No | ./data/tasks.json | Path to task storage file |
| `CUSTOMER_WHITELIST_FILE` | No | ./data/bestandskunden.json | Path to customer whitelist |
| `KB_PATH` | No | ./kb | Path to knowledge base directory |
| `LOG_LEVEL` | No | INFO | Logging level (DEBUG, INFO, WARNING, ERROR) |

### Twilio Webhook Setup

1. Log in to [Twilio Console](https://console.twilio.com)
2. Navigate to: **Messaging** → **Send and receive with WhatsApp** → **Sandbox Settings**
3. Set the Webhook URL to: `https://your-domain.com/webhook`
4. Set HTTP method to: **POST**
5. Save changes

For production, use your actual WhatsApp Business Account instead of Sandbox.

## Local Development

### Start the Development Server

```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Run with Flask development server
python -m agent.main
```

The server will start at `http://localhost:5000`.

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=agent tests/

# Run specific test file
pytest tests/test_claude_agent.py -v
```

### Local Webhook Testing

For testing webhooks locally, use a tunneling service like **ngrok**:

```bash
# Install ngrok (if not already installed)
brew install ngrok  # or download from ngrok.com

# Start ngrok tunnel
ngrok http 5000

# Use the generated URL (e.g., https://abc123.ngrok.io) for Twilio webhook
```

Update Twilio webhook URL to: `https://your-ngrok-url.ngrok.io/webhook`

### Database Inspection

```bash
# View stored tasks
cat data/tasks.json | python -m json.tool

# View Bestandskunden list
cat data/bestandskunden.json | python -m json.tool
```

## Deployment

### Option 1: Railway.app (Recommended)

Railway.app provides seamless deployment with automatic deployments from Git.

#### Prerequisites
- GitHub account with repository access
- Railway account ([railway.app](https://railway.app))

#### Steps

1. **Connect Repository**
   - Log in to Railway
   - Click "New Project" → "Deploy from GitHub"
   - Select your repository

2. **Set Environment Variables**
   - In Railway dashboard: **Project** → **Variables**
   - Add all required variables (see Configuration section)
   - Sensitive variables (API keys) → Railway automatically encrypts them

3. **Configure Deployment**
   - Railway automatically detects `railway.toml`
   - Service uses Dockerfile for containerization
   - Health checks configured automatically

4. **Deploy**
   - Push to main branch (or your configured branch)
   - Railway automatically builds and deploys
   - Monitor deployment in Railway dashboard

5. **Access Your Service**
   - Railway provides a public URL
   - Use this URL for Twilio webhooks: `https://your-railway-url.com/webhook`

#### Monitoring
```bash
# View logs in Railway dashboard or via CLI
railway logs --follow
```

### Option 2: Heroku Deployment

```bash
# Login to Heroku
heroku login

# Create app
heroku create tecis-agent

# Add buildpacks
heroku buildpacks:add heroku/python

# Set environment variables
heroku config:set CLAUDE_API_KEY=sk-ant-...
heroku config:set TWILIO_ACCOUNT_SID=AC...
# ... set other variables

# Deploy
git push heroku main

# View logs
heroku logs --tail
```

### Option 3: Docker Deployment

#### Build Locally

```bash
# Build image
docker build -t tecis-agent:latest .

# Run container
docker run \
  -p 5000:5000 \
  -e CLAUDE_API_KEY=sk-ant-... \
  -e TWILIO_ACCOUNT_SID=AC... \
  -e TWILIO_AUTH_TOKEN=... \
  -e TWILIO_WHATSAPP_FROM=whatsapp:+... \
  tecis-agent:latest

# Test health endpoint
curl http://localhost:5000/health
```

#### Push to Container Registry

```bash
# Tag for Docker Hub
docker tag tecis-agent:latest your-username/tecis-agent:latest

# Push
docker push your-username/tecis-agent:latest

# Or use GitHub Container Registry
docker tag tecis-agent:latest ghcr.io/your-username/tecis-agent:latest
docker push ghcr.io/your-username/tecis-agent:latest
```

#### Docker Compose (Local Development)

```yaml
version: '3.8'

services:
  agent:
    build: .
    ports:
      - "5000:5000"
    environment:
      CLAUDE_API_KEY: ${CLAUDE_API_KEY}
      TWILIO_ACCOUNT_SID: ${TWILIO_ACCOUNT_SID}
      TWILIO_AUTH_TOKEN: ${TWILIO_AUTH_TOKEN}
      TWILIO_WHATSAPP_FROM: ${TWILIO_WHATSAPP_FROM}
      FLASK_ENV: development
    volumes:
      - ./agent:/app/agent
      - ./kb:/app/kb
      - ./data:/app/data
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:5000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
```

Run with: `docker-compose up`

## API Reference

### Webhook Endpoint

**POST** `/webhook`

Receives incoming WhatsApp messages from Twilio.

**Request Body:**
```json
{
  "From": "whatsapp:+49123456789",
  "Body": "Was kann ich bei Altersvorsorge beachten?"
}
```

**Response:**
```json
{
  "success": true,
  "message_id": "SM1234567890abcdef",
  "response": "Gerne helfe ich Ihnen..."
}
```

### Health Check

**GET** `/health`

Returns service health status.

**Response (200 OK):**
```json
{
  "status": "healthy",
  "timestamp": "2025-05-14T12:34:56Z",
  "checks": {
    "database": "ok",
    "knowledge_base": "ok",
    "twilio": "configured"
  }
}
```

### Task Management

**GET** `/tasks`

List all tasks.

**Response:**
```json
{
  "tasks": [
    {
      "id": "task_001",
      "customer": "whatsapp:+49123456789",
      "type": "escalation",
      "status": "pending",
      "created_at": "2025-05-14T12:00:00Z"
    }
  ]
}
```

**POST** `/tasks`

Create a new task.

**Request Body:**
```json
{
  "customer": "whatsapp:+49123456789",
  "type": "escalation",
  "description": "Customer requested human assistance"
}
```

**GET** `/tasks/{task_id}`

Get task details.

**PUT** `/tasks/{task_id}`

Update task status.

**Request Body:**
```json
{
  "status": "completed"
}
```

### Customer Management

**GET** `/bestandskunden`

List all approved customers.

**POST** `/bestandskunden`

Add customer to whitelist.

**Request Body:**
```json
{
  "phone_number": "+49123456789",
  "name": "Max Mustermann",
  "customer_id": "CUST_001"
}
```

**DELETE** `/bestandskunden/{customer_id}`

Remove customer from whitelist.

## Knowledge Base Management

### Structure

Each KB category should contain markdown files with structured information:

```markdown
# Product Name

## Overview
Brief product description.

## Key Features
- Feature 1
- Feature 2

## Coverage
What is covered by this product.

## Exclusions
What is NOT covered.

## Premium Calculation
How premiums are determined.

## FAQ
Common customer questions and answers.
```

### Adding New Content

1. **Create/Edit Markdown File**
   ```bash
   vim kb/altersvorsorge/new_product.md
   ```

2. **Use Clear Structure**
   - Use heading hierarchy (#, ##, ###)
   - Use bullet points for lists
   - Include FAQs section
   - Add examples where helpful

3. **Indexing**
   - Changes are picked up automatically on next request
   - No manual re-indexing needed
   - Restart agent for major structural changes

### Knowledge Base Best Practices

- **Clarity** - Use clear, jargon-minimal language
- **Structure** - Organize logically with headings
- **Examples** - Include real-world examples
- **Updates** - Keep content current with product changes
- **Version Control** - Commit KB changes to Git
- **Testing** - Test queries against new content

### Semantic Search

Claude's RAG system performs semantic search across the knowledge base:
- It understands meaning, not just keywords
- Can find relevant content even with different wording
- Uses embeddings for similarity matching
- Retrieves top 3-5 most relevant documents

## Bestandskunden Setup

### Overview

Bestandskunden (existing customers) are approved WhatsApp users who have access to the bot. Access control is enforced through a JSON whitelist.

### Whitelist File Structure

**File:** `data/bestandskunden.json`

```json
{
  "customers": [
    {
      "phone_number": "+49123456789",
      "name": "Max Mustermann",
      "customer_id": "CUST_001",
      "email": "max@example.com",
      "added_date": "2025-01-15",
      "status": "active"
    },
    {
      "phone_number": "+49987654321",
      "name": "Erika Musterfrau",
      "customer_id": "CUST_002",
      "email": "erika@example.com",
      "added_date": "2025-02-20",
      "status": "active"
    }
  ]
}
```

### Adding Customers

**Via API:**
```bash
curl -X POST http://localhost:5000/bestandskunden \
  -H "Content-Type: application/json" \
  -d '{
    "phone_number": "+49123456789",
    "name": "Max Mustermann",
    "customer_id": "CUST_001",
    "email": "max@example.com"
  }'
```

**Manually:**
1. Edit `data/bestandskunden.json`
2. Add customer object with required fields
3. Save and commit

### Removing Customers

**Via API:**
```bash
curl -X DELETE http://localhost:5000/bestandskunden/CUST_001
```

**Manually:**
1. Remove customer object from JSON file
2. Save and commit

### Bulk Import

Create `import.json`:
```json
{
  "customers": [
    {"phone_number": "+49...", "name": "...", "customer_id": "...", "email": "..."},
    {"phone_number": "+49...", "name": "...", "customer_id": "...", "email": "..."}
  ]
}
```

Then run:
```bash
python -c "
import json
existing = json.load(open('data/bestandskunden.json'))
new = json.load(open('import.json'))
existing['customers'].extend(new['customers'])
json.dump(existing, open('data/bestandskunden.json', 'w'), indent=2)
"
```

### Access Control Flow

1. Twilio webhook receives message from `+49123456789`
2. CustomerFilter checks whitelist for phone number
3. If found and status is "active" → Allow access
4. If not found or status is "inactive" → Reject with message
5. Agent processes message only for approved customers

## Troubleshooting

### Common Issues

#### 1. "Missing required environment variables"

**Problem:** Service won't start due to missing config.

**Solution:**
```bash
# Check your .env file has all required variables
cat .env

# Verify these are present:
# - CLAUDE_API_KEY
# - TWILIO_ACCOUNT_SID
# - TWILIO_AUTH_TOKEN
# - TWILIO_WHATSAPP_FROM

# For Railway/Heroku, verify variables are set in dashboard
```

#### 2. "Customer not in Bestandskunden whitelist"

**Problem:** Valid customer gets rejected.

**Solution:**
```bash
# Check whitelist
python -c "import json; print(json.dumps(json.load(open('data/bestandskunden.json')), indent=2))"

# Verify phone number format matches (include country code)
# Add customer if missing

# Ensure status is "active"
```

#### 3. "Failed to initialize Knowledge Base"

**Problem:** KB directory not found or corrupted.

**Solution:**
```bash
# Verify KB structure
ls -la kb/

# Should see subdirectories:
# - altersvorsorge/
# - krankenversicherung/
# - rentenversicherung/
# - sachversicherung/
# - investment/

# If missing, restore from repository:
git checkout kb/
```

#### 4. "Claude API authentication failed"

**Problem:** Invalid or expired API key.

**Solution:**
```bash
# Verify API key format (starts with sk-ant-)
echo $CLAUDE_API_KEY

# Generate new key at console.anthropic.com if needed

# Update .env (local) or Railway/Heroku variables (production)
```

#### 5. "Twilio webhook not receiving messages"

**Problem:** Bot doesn't respond to WhatsApp messages.

**Solution:**
```bash
# 1. Verify webhook URL is correct in Twilio Console
#    Should be: https://your-domain.com/webhook

# 2. Check service is responding
curl https://your-domain.com/health

# 3. View logs
#    Railway: railway logs --follow
#    Heroku: heroku logs --tail
#    Local: Check console output

# 4. Verify Twilio credentials in environment
#    TWILIO_ACCOUNT_SID should start with AC
#    TWILIO_WHATSAPP_FROM should be: whatsapp:+<number>

# 5. Test webhook locally with ngrok first
ngrok http 5000
# Use generated URL in Twilio Console
```

#### 6. "Port already in use"

**Problem:** Can't start local server on port 5000.

**Solution:**
```bash
# Find process using port 5000
lsof -i :5000

# Kill process (replace PID)
kill -9 <PID>

# Or use different port
FLASK_PORT=5001 python -m agent.main
```

#### 7. "Tests failing"

**Problem:** Test suite fails with errors.

**Solution:**
```bash
# Run tests with verbose output
pytest -v

# Run specific test
pytest tests/test_specific.py::test_name -v

# Check test dependencies
pip install -r requirements.txt

# Ensure .env is not required for tests
# Tests should mock external APIs
```

### Debug Mode

Enable debug logging:

```bash
# Local development
FLASK_ENV=development LOG_LEVEL=DEBUG python -m agent.main

# In code
import logging
logging.basicConfig(level=logging.DEBUG)
```

View detailed logs to understand flow:
- Customer filter decisions
- KB retrieval results
- Claude API responses
- Twilio message delivery

### Health Check

Monitor service health:

```bash
# Check service status
curl http://localhost:5000/health

# Continuously monitor
watch -n 2 'curl -s http://localhost:5000/health | jq .'

# From deployment (Railway/Heroku)
curl https://your-app-url.com/health
```

## Cost Overview

### API Costs

#### Anthropic Claude API
- **Input tokens:** $0.80 per 1M tokens
- **Output tokens:** $2.40 per 1M tokens
- Typical message: ~300 input tokens, ~150 output tokens
- **Per message cost:** ~$0.00036 (very low)

#### Twilio WhatsApp
- **Inbound message:** $0.0079
- **Outbound message:** $0.0123
- **Per conversation turn (inbound + outbound):** ~$0.02
- **1000 messages/month:** ~$20

### Deployment Costs

#### Railway.app
- **Free tier:** 500 GB-hours/month
- **Typical usage:** 2-5 GB-hours/month (small bot)
- **Cost:** Free to $5/month depending on usage
- No cold starts, automatic scaling

#### Heroku
- **Hobby tier:** $7/month
- **Standard tier:** $25/month+ with auto-scaling
- Cold start after 30 min inactivity (free tier)

#### Docker (Self-Hosted)
- **AWS EC2 t2.micro:** ~$9/month
- **DigitalOcean Droplet:** $5-6/month
- **Scaleway:** €3-10/month
- Full control, pay for compute

### Estimate for 1000 Messages/Month

| Component | Cost |
|-----------|------|
| Claude API | $0.36 |
| Twilio WhatsApp | $20 |
| Hosting (Railway) | $0-5 |
| **Total** | **~$20-25/month** |

### Cost Optimization Tips

1. **Batch operations** - Process multiple tasks together
2. **Knowledge base caching** - Cache frequently accessed articles
3. **Rate limiting** - Implement per-customer rate limits
4. **Escalation strategy** - Escalate complex issues early
5. **Monitor usage** - Set up spending alerts in Railway/Anthropic

## Contact & Support

### Project Information
- **Repository:** [github.com/tecis/whatsapp-agent](https://github.com/tecis/whatsapp-agent)
- **Issues:** GitHub Issues
- **Discussions:** GitHub Discussions

### Support Channels
- **Email:** support@tecis.example.com
- **Documentation:** This README and code comments
- **Logs:** Check deployment platform logs (Railway, Heroku, etc.)

### Additional Resources
- [Anthropic Claude Documentation](https://docs.anthropic.com)
- [Twilio WhatsApp API Docs](https://www.twilio.com/docs/whatsapp)
- [Flask Documentation](https://flask.palletsprojects.com)
- [Railway.app Documentation](https://docs.railway.app)

---

**Last Updated:** May 14, 2025  
**Version:** 1.0.0  
**Status:** Production Ready

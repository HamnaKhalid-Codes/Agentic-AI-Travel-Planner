# Roamly – Agentic AI Travel Planner

Roamly is an AI-powered travel planning application built using React, FastAPI, LangGraph, and locally hosted Ollama language models. It helps users research travel destinations and generate useful travel recommendations through natural language conversations.

## 1. Features

- **AI-Powered Travel Planning:** Generate travel recommendations using natural language prompts.
- **Agentic AI Architecture:** Use LangGraph to coordinate the AI agent and its tools.
- **Destination Research:** Retrieve travel-related information using Tavily Search.
- **Weather Information:** Retrieve weather information through a weather tool.
- **Conditional Itinerary Generation:** Generate day-by-day itineraries when users explicitly request them.
- **AI Response Synthesis:** Convert research results into concise, structured Markdown responses.
- **User Authentication:** User registration and login.
- **Conversation Management:** Store and manage conversations and messages.
- **Local LLM Integration:** Run Qwen locally through Ollama.

## 2. Technologies Used

| Component | Technology |
|---|---|
| Frontend | React, Tailwind CSS, Vite |
| Backend | Python, FastAPI |
| Agent Framework | LangGraph |
| LLM Integration | LangChain, Ollama |
| Language Model | Qwen 3.5 (4B) |
| Travel Research | Tavily Search |
| Weather | Open-Meteo |
| Database | SQLite |

## 3. Agent Architecture

Roamly uses an agent-based workflow to understand travel requests, retrieve relevant information, and generate travel recommendations.

### Workflow

1. The user submits a travel-related request.
2. The Qwen model interprets the request.
3. LangGraph manages the agent workflow.
4. The agent can use Tavily Search to retrieve destination information.
5. The weather tool retrieves weather information when needed.
6. Research results are processed and synthesized into a structured response.
7. The final travel plan is returned to the frontend.

## 4. Project Structure

```text
Agentic-AI-Travel-Planner/
│
├── backend/
│   ├── agent.py
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── pyproject.toml
│   ├── uv.lock
│   └── ...
│
├── frontend/
│   ├── public/
│   ├── src/
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
│
├── images/
│   ├── chat1.png
│   ├── chat2.png
│   ├── travel.png
│   ├── travel3.png
│   ├── travel4.png
│   └── travel5.png
│
├── .gitignore
└── README.md
```

## 5. Local AI Model

Roamly uses Ollama to run the Qwen 3.5 (4B) model locally.

Pull the model:

```bash
ollama pull qwen3.5:4b
```

Make sure Ollama is installed and running before using the application.

No external LLM API is required for the local model integration. Tavily Search requires an API key for travel research.

## 6. Application Screenshots

### AI Travel Chat

![Roamly Chat Interface 1](images/chat1.PNG)

![Roamly Chat Interface 2](images/chat2.png)

### Generated Travel Plans

![Roamly Travel Plan 1](images/travel.PNG)

![Roamly Travel Plan 2](images/travel3.PNG)

![Roamly Travel Plan 3](images/travel4.PNG)

![Roamly Travel Plan 4](images/travel5.PNG)
## 7. Getting Started

### Prerequisites

- Python
- Node.js and npm
- Ollama
- Git
- UV package manager

### 1. Clone the repository

```bash
git clone https://github.com/HamnaKhalid-Codes/Agentic-AI-Travel-Planner.git
cd Agentic-AI-Travel-Planner
```

### 2. Configure the environment

Create a `.env` file inside the backend directory:

```env
TAVILY_API_KEY=your_tavily_api_key
```

Keep your API keys and environment secrets private. Never upload your `.env` file to GitHub.

### 3. Start the backend

Navigate to the project root and install backend dependencies:

```powershell
cd backend
uv sync
cd ..
```

Start the FastAPI server:

```powershell
backend\.venv\Scripts\python.exe -m uvicorn main:app --app-dir .\backend --reload --port 8002
```

Backend runs at:

`http://127.0.0.1:8002`

### 4. Start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local frontend URL displayed by Vite in your terminal.

### 5. Start Ollama

Make sure Ollama is running and the required model is available:

```bash
ollama pull qwen3.5:4b
```

## 8. Future Improvements

- Learning from user travel preferences.
- Feedback-based travel recommendations.
- Personalized destination ranking.
- Live flight information integration.
- Hotel booking integration.
- Interactive maps and route planning.
- Improved recommendation accuracy.

## 9. Project Note

Flight information and hotel booking are not currently connected to live booking providers.

Learning-based recommendations and feedback-driven personalization are planned future improvements and are not yet implemented.

## Author

Developed as a hands-on project exploring Agentic AI, LangGraph, local LLMs, and full-stack AI application development.

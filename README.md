# ✈️ SkyRoute AI — Agentic AI Travel & Multi-Tool Calling Platform

> **Day 40: Function Calling and Tool Calling Fundamentals**  
> *A Production-Ready Multi-Tool AI Agent & Modern Aviation Portal with Live REST APIs, Stateful Booking Engine, and Intelligent Agentic Orchestration.*

---

## 🌟 Overview: What is Agentic AI & How It Works Here?

Traditional chatbots simply generate statistical text based on their pre-training data—they cannot take real-world actions, check real-time data, or know today's live weather or flight schedules.

**SkyRoute AI** transforms a Large Language Model into an **Autonomous Agentic AI** using **Function Calling / Tool Calling**. The agent follows the complete **ReAct (Reasoning + Action) Agentic Loop**:

```mermaid
flowchart TD
    User([👤 User Natural Language Input]) --> Agent[🤖 Agentic Reasoning Engine]
    Agent -->|1. Reason & Select Tools| Schemas[📋 JSON Tool Schemas]
    Schemas -->|2. Generate Structured Inputs| Dispatcher[⚡ Tool Dispatcher]
    
    subgraph ExecutionLayer [🛠️ Live Tool Execution Layer]
        Dispatcher --> T1[✈️ search_flights]
        Dispatcher --> T2[🎫 book_ticket]
        Dispatcher --> T3[📋 get_my_bookings]
        Dispatcher --> T4[❌ cancel_booking]
        Dispatcher --> T5[🌤️ get_weather Open-Meteo API]
        Dispatcher --> T6[🕒 get_current_time Zoneinfo]
        Dispatcher --> T7[💱 convert_currency Frankfurter API]
        Dispatcher --> T8[🧮 calculate_trip_budget]
    end

    ExecutionLayer -->|3. Structured JSON Outputs| Agent
    Agent -->|4. Synthesize Friendly Response| Output([💬 Response & Live Portal Update])
```

---

## 🛠️ The 8 Core Tools Implemented

Every tool in SkyRoute AI operates under strict **Structured Inputs $\rightarrow$ Execution $\rightarrow$ Structured Outputs** contracts.

| # | Tool Name | Purpose | Live Source / Backend | Structured Inputs |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **`search_flights`** | Queries global & domestic flight schedules, airlines (*IndiGo, Air India, Vistara, Air China, United, Emirates*), aircraft models (*Boeing 787, Airbus A350*), and baggage allowances. | Corridor Flight Engine | `origin`, `destination`, `travel_class`, `passengers` |
| **2** | **`book_ticket`** | Stateful reservation engine that creates official PNR references (`SKY-XXXXX`), e-tickets, seat assignments, and boarding gate allocations. | `bookings.json` Engine | `flight_number`, `passenger_name`, `origin`, `destination`, `cabin_class`, `seats` |
| **3** | **`get_my_bookings`** | Retrieves all active confirmed reservations and boarding passes. | Stateful Store | *(No parameters)* |
| **4** | **`cancel_booking`** | Cancels a specific booking reference (`SKY-XXXXX`) or all active tickets (`"ALL"`) and calculates refund amounts. | Stateful Engine | `booking_ref` |
| **5** | **`get_weather`** | Fetches live temperature (°C & °F), humidity, wind speeds, weather condition emojis, and 3-day forecasts for any city or airport. | **Open-Meteo Live REST API** | `location` (e.g. *Bangalore*, *Chitradurga*, *Tokyo*) |
| **6** | **`get_current_time`** | Fetches real-time airport clock, current date, weekday, and UTC timezone offset. | Python `zoneinfo` + IANA database | `location` (e.g. *Tokyo*, *London*, *Delhi*) |
| **7** | **`convert_currency`** | Performs real-time foreign exchange currency conversion with live exchange rates. | **Frankfurter Live Forex API** | `amount`, `from_currency`, `to_currency` |
| **8** | **`calculate_trip_budget`** | Calculates itemized trip expenses (flight fares + baggage fees + hotel nights + daily allowances). | Financial Calc Engine | `ticket_price`, `passengers`, `baggage_fee`, `hotel_per_night`, `nights`, `daily_expense_per_person` |

---

## 🧠 How Agentic AI Multi-Tool Capabilities Function

### 1. Parallel Tool Calling (Multi-Tool Dispatch)
When a user asks a complex multi-part inquiry:
> *"I want to fly from America to China for 1 adult. What is the ticket price, current weather in Beijing, local time, and how much is 860 USD in CNY?"*

The agentic AI analyzes the prompt and triggers **4 tools simultaneously**:
1. `search_flights(origin="America", destination="China", passengers=1)`
2. `get_weather(location="Beijing")`
3. `get_current_time(location="Beijing")`
4. `convert_currency(amount=860, from_currency="USD", to_currency="CNY")`

It aggregates all 4 structured outputs and synthesizes a single, cohesive briefing.

---

### 2. Autonomous Action & State Mutation
When the user asks to book or cancel:
> *"Book a ticket on CA982 for Alex Morgan from New York to Beijing"*

The agent directly executes `book_ticket()`, issues a verified PNR (`SKY-46588`), generates an electronic boarding pass, and **updates the web application's live trips counter in real time**.

---

### 3. Typo Tolerance & Natural Language Normalization
Even if the user makes typos:
> *"what is the current wether in chitradurga"*

The agent recognizes the intent (`get_weather`), normalizes `"chitradurga"` to Karnataka, India, queries Open-Meteo REST API, and returns live temperature and cloud coverage.

---

## 🏗️ Project Architecture & File Organization

```
d:/Day 40 – Function Calling and Tool Calling Fundamentals/
│
├── tools.py            # The 8 Python tools, Live REST APIs, and stateful booking engine
├── schemas.py          # Strict JSON Schemas for OpenAI & Google Gemini function declarations
├── agent.py            # Multi-model reasoning engine (Gemini 2.5 Flash, OpenAI GPT-4o, Offline Simulator)
├── server.py           # FastAPI web backend with REST endpoints & hot-reload support
├── static/index.html   # Modern responsive Airline Portal UI + Interactive Search + Boarding Passes + AI Copilot
├── main.py             # Interactive CLI & educational scenario demo runner
├── test_tools.py       # Comprehensive pytest unit tests for all 8 tools (8/8 Passing)
├── test_pipeline.py    # End-to-end integration tests for FastAPI, UI, and Tool Pipelines (5/5 Passing)
├── bookings.json       # Persistent stateful store for confirmed airline reservations
├── .env.example        # Template for Gemini / OpenAI API keys (Optional)
├── .gitignore          # Production gitignore protecting secrets, caches, and logs
└── README.md           # This comprehensive guide
```

---

## 🚀 Quickstart Guide

### 1. Installation
Ensure Python 3.10+ is installed, then install required dependencies:
```bash
pip install fastapi uvicorn requests pytest pydantic google-genai openai python-dotenv
```

### 2. Run the Web Application
Start the FastAPI server with live hot-reload:
```bash
python server.py
```
Open your browser at **`http://127.0.0.1:8000`**.

### 3. Run the Automated Test Suite
Verify that all 8 tools, intent parsers, and API pipelines pass:
```bash
pytest test_tools.py test_pipeline.py -v
```
*(All 13 tests will execute and pass)*.

### 4. Interactive CLI Mode
To test tools directly in your terminal:
```bash
python main.py
```

---

## 🔑 AI Engine Modes Supported

1. **Offline Simulator Mode (Default — Zero Key Required)**:
   - Evaluates intent locally and executes real live REST APIs (**Open-Meteo Live Weather**, **Frankfurter Forex**, **Python Zoneinfo Clocks**, **Stateful Booking JSON**).
2. **Google Gemini Mode**:
   - Uses `gemini-2.5-flash` with Google GenAI SDK `tools` array. Set `GEMINI_API_KEY` in `.env`.
3. **OpenAI Mode**:
   - Uses `gpt-4o-mini` with standard `tools` schema format. Set `OPENAI_API_KEY` in `.env`.

---

## 🎓 Day 40 Learning Outcomes Checklist

- [x] **Module 1**: Understood function calling, tool encapsulation, and LLM orchestration.
- [x] **Module 2**: Defined standardized JSON tool schemas for OpenAI and Google Gemini formats.
- [x] **Module 3**: Enforced strictly typed structured inputs and deterministic structured JSON outputs.
- [x] **Module 4**: Implemented multi-tool selection, parallel dispatch, and execution flow.
- [x] **Module 5**: Built a full-stack, interactive airline booking web application with AI Copilot.
- [x] **Module 6**: Developed automated unit test suites, pipeline integration tests, and error recovery.

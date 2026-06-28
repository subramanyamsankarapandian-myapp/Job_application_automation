# 03 UI Architecture - Job Acquisition Platform v2.0

## 1. Web Portal Topology
The platform's frontend dashboard functions as a lightweight, local Control Portal hosted on port `5000`. The server runs inside `dashboard.py` using Python's standard `http.server` library, making it highly portable with zero third-party dependencies (like Flask or FastAPI) required.

```mermaid
graph LR
    User([User Browser]) <-->|HTTP/REST| S[dashboard.py - Port 5000]
    S <-->|IPC File| IPC[logs/active_run.json]
    S <-->|Database| DB[(applications.db)]
```

---

## 2. API Schema Definitions

The server implements three core API endpoints:

### 2.1 Get Stats
* **Endpoint**: `GET /api/stats`
* **Content-Type**: `application/json`
* **Response Payload**:
  ```json
  {
    "total_applications": 128,
    "applied": 85,
    "skipped": 32,
    "needs_review": 4,
    "failed": 7,
    "top_skills": [
      {"skill": "Python", "count": 42},
      {"skill": "SQL", "count": 35}
    ],
    "current_job": "Senior Data Engineer at Netflix",
    "runtime_seconds": 452,
    "agent_status": "Reviewing"
  }
  ```
* **Description**: Compiles SQLite query statistics with real-time status data loaded from `logs/active_run.json` (IPC mechanism updated by the executing `agent.py`).

### 2.2 Get Applications
* **Endpoint**: `GET /api/applications`
* **Content-Type**: `application/json`
* **Description**: Retrieves the complete history of applications ordered by date/time.

### 2.3 Post Action
* **Endpoint**: `POST /api/action`
* **Request Payload**:
  ```json
  {
    "id": 142,
    "action": "approve" 
  }
  ```
  *(Supported actions: `"approve"`, `"reject"`, `"skip"`)*
* **Response Payload**:
  ```json
  {
    "success": true,
    "new_status": "SUCCESS"
  }
  ```
* **Description**: Modifies the application record in the SQLite database. If approved, the agent loop (monitoring DB updates) proceeds to submit the application.

---

## 3. Frontend Client Architecture
The interface is served as a Single Page Application (SPA) embedded directly in the python handler class (`DashboardHandler.get_html_content()`).

### 3.1 Key Modules
* **Glassmorphic Presentation Layer**: Designed using modern HSL colors, high-blur glass containers (`backdrop-filter: blur(16px)`), CSS grid/flex structures, and custom gradients.
* **State Management**: Built with pure JavaScript `async/await` fetch calls and standard event listeners. Renders dynamic UI tables, stats tiles, and confirmation buttons.
* **Polling Loops**: Polls `/api/stats` every 3 seconds to update the current job card, active state, and runtime metrics without page reloads.

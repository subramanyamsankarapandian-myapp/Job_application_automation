# 12 Testing - Job Acquisition Platform v2.0

## 1. Testing Framework Overview
The testing architecture covers functional correctness, date and duration mathematical models, LLM customization templates, database integrity, and system stability under high iteration rates. It consists of two primary test runners:
* **`validation_suite.py`**: Functional unit and integration test suite.
* **`stress_test_simulator.py`**: Performance diagnostics and load test simulator.

```mermaid
graph TD
    A[Test Suite Runner] --> B[validation_suite.py]
    A --> C[stress_test_simulator.py]
    B --> B1[Unit: Resume Parsing & Date Math]
    B --> B2[Unit: Question Answering Engine]
    B --> B3[Integration: SQLite DB & Tailoring]
    C --> C1[Load: 100-Job DB Write Spurt]
    C --> C2[Perf: CPU/Memory Resource Profiler]
    C --> C3[Stress: Concurrency WAL Locking Validation]
```

---

## 2. Validation Suite (`validation_suite.py`)

### 2.1 Test Cases:
1. **`test_resume_parser`**: Verifies that PDF textual patterns are parsed correctly and checks that contact details and skill structures are extracted into JSON attributes.
2. **`test_date_calculator`**: Simulates various date structures (e.g., `"July 2022"`, `"Present"`, `"07/2022"`) to ensure date parsing and concurrent experience overlap math are accurate.
3. **`test_matching_engine`**: Simulates mock job descriptions (e.g., qualifying roles vs mismatched roles) to verify that V2 matching scores correctly trigger or skip applications based on `min_matching_score`.
4. **`test_resume_tailoring`**: Generates customized resumes and validates that matching bullet points are correctly sorted to the top of employment listings.
5. **`test_database_flow`**: Validates basic database commands (insertion, duplication prevention queries, and status modifications).

---

## 3. Stress Test Simulator (`stress_test_simulator.py`)

### 3.1 DB Load & Concurrency Simulation:
* **100-Iteration Burst**: Simulates writing 100 job records to the SQLite database in rapid succession.
* **WAL Mode Validation**: Validates that concurrent reads from the dashboard server do not cause database locks (`sqlite3.OperationalError: database is locked`) when WAL mode is active.

### 3.2 Resource Diagnostics:
* Uses the `psutil` library to collect CPU usage percentages and RAM footprint (RSS memory metrics) at the start, midpoint, and completion of stress runs, ensuring memory leaks do not occur over long-running automation processes.
* Validates Word COM API cleanup: ensures Word processes are closed after docx-to-pdf conversions.

---

## 4. Run Execution Commands
To execute the testing framework:
```powershell
# Run unit and integration tests
python validation_suite.py

# Run resource stress and DB concurrency simulation
python stress_test_simulator.py
```

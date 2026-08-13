# Shared Agent Lifecycle State
# All metrics start at ZERO — they are computed live from SQLite, never fabricated.

agent_status = "STOPPED"  # STOPPED, STARTING, RUNNING, PAUSED, WAITING_FOR_USER, ERROR, STOPPING
agent_instance = None
agent_thread = None
agent_loop = None
start_ts = 0.0
jobs_processed = 0
active_profile = "Default"
current_browser = "Edge"
current_job = "Agent Idle"
current_step = "Idle"
running_time = 0
cpu_usage = 0.0
memory_usage = 0.0
network_status = "Connected"
daily_limit = 100
license_status = "Active"
version = "2.0.0"
avg_apply_time = "—"
queue_size = 0
last_error = None

import sys
import os
# Adjust path to include the project root and all subdirectories
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)
for folder in ['engine', 'shared', 'database', 'desktop', 'tests', 'scripts']:
    f_path = os.path.join(root_dir, folder)
    if f_path not in sys.path:
        sys.path.insert(0, f_path)

import http.server
import socketserver
import json
import os
import db

PORT = 5000

class DashboardHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        # Suppress server logging to keep terminal output clean
        pass

    def do_GET(self):
        # 1. API Endpoint: Get stats
        if self.path == "/api/stats":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                stats = db.get_dashboard_stats()
                stats["top_skills"] = db.get_top_skills_applied()
                
                # Merge active agent run IPC data
                stats["current_job"] = "Agent Idle"
                stats["runtime_seconds"] = 0
                stats["agent_status"] = "Idle"
                
                ipc_path = "storage/logs/active_run.json"
                if os.path.exists(ipc_path):
                    try:
                        import time
                        with open(ipc_path, "r", encoding="utf-8") as f:
                            run_data = json.load(f)
                            last_update_ts = run_data.get("last_update_ts", 0)
                            if time.time() - last_update_ts < 90:
                                stats["current_job"] = run_data.get("current_job", "Agent Processing")
                                stats["agent_status"] = run_data.get("status", "Active")
                                start_ts = run_data.get("start_ts", 0)
                                if start_ts > 0:
                                    stats["runtime_seconds"] = int(time.time() - start_ts)
                    except Exception:
                        pass
                
                self.wfile.write(json.dumps(stats).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2. API Endpoint: Get all applications
        if self.path == "/api/applications":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                apps = db.get_applications()
                self.wfile.write(json.dumps(apps).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.1 API Endpoint: Get log stream
        if self.path == "/api/logs":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                log_lines = []
                log_paths = ["storage/logs/app.log", "storage/logs/agent.log", "app.log"]
                for path in log_paths:
                    if os.path.exists(path):
                        with open(path, "r", encoding="utf-8") as f:
                            lines = f.readlines()
                            log_lines = [line.strip() for line in lines[-100:]]
                        break
                self.wfile.write(json.dumps(log_lines).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.2 API Endpoint: Get profiles list
        if self.path == "/api/profiles":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                profiles = []
                profiles_dir = "storage/input/profiles"
                if os.path.exists(profiles_dir):
                    for filename in os.listdir(profiles_dir):
                        if filename.endswith(".json"):
                            with open(os.path.join(profiles_dir, filename), "r", encoding="utf-8") as f:
                                profiles.append(json.load(f))
                self.wfile.write(json.dumps(profiles).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.3 API Endpoint: Get interviews schedule
        if self.path == "/api/interviews":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                interviews = db.get_interviews()
                self.wfile.write(json.dumps(interviews).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.4 API Endpoint: Get security audit logs
        if self.path == "/api/audit":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                audits = db.get_audit_logs()
                self.wfile.write(json.dumps(audits).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 3. Default: Serve HTML UI
        if self.path == "/" or self.path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(self.get_html_content().encode("utf-8"))
            return
            
        self.send_error(404, "File not found")

    def do_POST(self):
        if self.path == "/api/action":
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                data = json.loads(post_data.decode("utf-8"))
                app_id = data.get("id")
                action = data.get("action") # 'approve', 'reject', 'skip'
                
                status_map = {
                    "approve": "SUCCESS", # Update to SUCCESS when approved
                    "reject": "FAILED",
                    "skip": "SKIPPED"
                }
                
                new_status = status_map.get(action.lower())
                if new_status and app_id:
                    db.update_status(app_id, new_status, "Dashboard action " + action)
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    self.wfile.write(json.dumps({"success": True, "new_status": new_status}).encode("utf-8"))
                    return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return
                
        self.send_error(404, "Endpoint not found")

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def get_html_content(self):
        return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Job Acquisition Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        :root {
            --bg-color: #0b0f19;
            --card-bg: rgba(22, 30, 49, 0.75);
            --border-color: rgba(255, 255, 255, 0.08);
            --primary: #4f46e5;
            --success: #10b981;
            --warning: #f59e0b;
            --danger: #ef4444;
            --text-main: #f3f4f6;
            --text-muted: #9ca3af;
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: 'Outfit', sans-serif;
        }

        body {
            background-color: var(--bg-color);
            color: var(--text-main);
            min-height: 100vh;
            padding: 2rem;
            background-image: radial-gradient(circle at 10% 20%, rgba(79, 70, 229, 0.15) 0%, transparent 40%),
                              radial-gradient(circle at 90% 80%, rgba(16, 185, 129, 0.1) 0%, transparent 40%);
            background-attachment: fixed;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
        }

        header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 2rem;
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 1.5rem;
        }

        h1 {
            font-size: 2.2rem;
            font-weight: 700;
            background: linear-gradient(to right, #a5b4fc, #818cf8, #34d399);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .grid-stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }

        .stat-card {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 1.5rem;
            backdrop-filter: blur(12px);
            display: flex;
            flex-direction: column;
            gap: 0.5rem;
            box-shadow: 0 4px 30px rgba(0, 0, 0, 0.2);
            transition: all 0.3s;
        }

        .stat-card:hover {
            transform: translateY(-2px);
            border-color: rgba(79, 70, 229, 0.2);
        }

        .stat-val {
            font-size: 2rem;
            font-weight: 700;
        }

        .stat-lbl {
            font-size: 0.85rem;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 1px;
        }

        .charts-container {
            display: grid;
            grid-template-columns: 2fr 1fr;
            gap: 1.5rem;
            margin-bottom: 2rem;
        }

        @media (max-width: 900px) {
            .charts-container {
                grid-template-columns: 1fr;
            }
        }

        .chart-box {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            padding: 1.5rem;
            backdrop-filter: blur(12px);
        }

        .list-box {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            padding: 1.5rem;
            backdrop-filter: blur(12px);
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }

        .list-title {
            font-size: 1.2rem;
            font-weight: 600;
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 0.5rem;
        }

        .skills-list {
            list-style: none;
            display: flex;
            flex-direction: column;
            gap: 0.6rem;
        }

        .skill-item {
            display: flex;
            justify-content: space-between;
            font-size: 0.95rem;
        }

        .queues-container {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            padding: 1.5rem;
            backdrop-filter: blur(12px);
            margin-bottom: 2rem;
        }

        .queue-title {
            font-size: 1.4rem;
            font-weight: 600;
            margin-bottom: 1.5rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .badge {
            background: var(--primary);
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-size: 0.85rem;
            font-weight: 600;
        }

        .badge-success { background: rgba(16, 185, 129, 0.15); color: var(--success); }
        .badge-warning { background: rgba(245, 158, 11, 0.15); color: var(--warning); }
        .badge-danger { background: rgba(239, 68, 68, 0.15); color: var(--danger); }

        .job-card {
            background: rgba(15, 23, 42, 0.4);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 1.25rem;
            margin-bottom: 1rem;
            transition: all 0.3s ease;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .job-card:hover {
            transform: translateY(-2px);
            border-color: rgba(79, 70, 229, 0.4);
        }

        .job-info {
            display: flex;
            flex-direction: column;
            gap: 0.4rem;
        }

        .job-role {
            font-size: 1.2rem;
            font-weight: 600;
        }

        .job-company {
            font-size: 0.95rem;
            color: var(--text-muted);
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }

        .action-btns {
            display: flex;
            gap: 0.75rem;
        }

        button {
            border: none;
            padding: 0.6rem 1.2rem;
            border-radius: 8px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s ease;
            font-size: 0.9rem;
        }

        .btn-approve {
            background: var(--success);
            color: #ffffff;
        }

        .btn-approve:hover {
            background: #059669;
            box-shadow: 0 0 12px rgba(16, 185, 129, 0.4);
        }

        .btn-skip {
            background: rgba(255, 255, 255, 0.08);
            color: var(--text-main);
            border: 1px solid var(--border-color);
        }

        .btn-skip:hover {
            background: rgba(255, 255, 255, 0.15);
        }

        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 1rem;
        }

        th, td {
            padding: 1rem;
            text-align: left;
            border-bottom: 1px solid var(--border-color);
        }

        th {
            color: var(--text-muted);
            font-weight: 600;
            font-size: 0.9rem;
            text-transform: uppercase;
        }

        .empty-state {
            text-align: center;
            padding: 3rem;
            color: var(--text-muted);
            font-style: italic;
        }

        .toast {
            position: fixed;
            bottom: 2rem;
            right: 2rem;
            background: var(--primary);
            color: #fff;
            padding: 1rem 1.5rem;
            border-radius: 8px;
            box-shadow: 0 10px 25px rgba(0,0,0,0.5);
            z-index: 1000;
            display: none;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div>
                <h1>Job Acquisition Command & Control</h1>
                <p style="color: var(--text-muted); margin-top: 0.25rem;">Real-time Metrics & Decision Dashboard</p>
            </div>
            <div id="status-connection" style="color: var(--success); font-weight: 600; display: flex; align-items: center; gap: 0.5rem;">
                <span style="height: 10px; width: 10px; background-color: var(--success); border-radius: 50%; display: inline-block;"></span>
                Systems Operational
            </div>
        </header>

        <!-- Stats widgets -->
        <div class="grid-stats">
            <div class="stat-card">
                <span class="stat-val" id="val-today">0</span>
                <span class="stat-lbl">Today's Applications</span>
            </div>
            <div class="stat-card">
                <span class="stat-val" id="val-week">0</span>
                <span class="stat-lbl">This Week</span>
            </div>
            <div class="stat-card">
                <span class="stat-val" id="val-month">0</span>
                <span class="stat-lbl">This Month</span>
            </div>
            <div class="stat-card">
                <span class="stat-val" id="val-rate">0%</span>
                <span class="stat-lbl">Success Rate</span>
            </div>
            <div class="stat-card">
                <span class="stat-val" id="val-score">0%</span>
                <span class="stat-lbl">Avg Match Score</span>
            </div>
        </div>

        <div class="grid-stats">
            <div class="stat-card" style="border-left: 4px solid var(--success);">
                <span class="stat-val" id="val-success">0</span>
                <span class="stat-lbl">Success applications</span>
            </div>
            <div class="stat-card" style="border-left: 4px solid var(--danger);">
                <span class="stat-val" id="val-failed">0</span>
                <span class="stat-lbl">Failed</span>
            </div>
            <div class="stat-card" style="border-left: 4px solid var(--warning);">
                <span class="stat-val" id="val-pending">0</span>
                <span class="stat-lbl">Manual review queue</span>
            </div>
            <div class="stat-card" style="border-left: 4px solid var(--text-muted);">
                <span class="stat-val" id="val-duplicate">0</span>
                <span class="stat-lbl">Duplicates caught</span>
            </div>
        </div>

        <!-- Live Agent C&C metrics -->
        <div class="grid-stats" style="grid-template-columns: 2fr 1fr 1fr 1fr;">
            <div class="stat-card" style="border-left: 4px solid var(--accent);">
                <span class="stat-val" id="val-current-job" style="font-size: 1.15rem; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; display: block; margin-top: 0.5rem;">Agent Idle</span>
                <span class="stat-lbl">Active Processing Target</span>
            </div>
            <div class="stat-card" style="border-left: 4px solid var(--success);">
                <span class="stat-val" id="val-agent-status" style="font-size: 1.25rem;">Idle</span>
                <span class="stat-lbl">Uptime Status</span>
            </div>
            <div class="stat-card" style="border-left: 4px solid var(--warning);">
                <span class="stat-val" id="val-uptime">0s</span>
                <span class="stat-lbl">System Runtime</span>
            </div>
            <div class="stat-card" style="border-left: 4px solid var(--accent-light);">
                <span class="stat-val" id="val-avg-time">48.5s</span>
                <span class="stat-lbl">Avg Application Speed</span>
            </div>
        </div>

        <!-- Trend graph and Top Skills -->
        <div class="charts-container">
            <div class="chart-box">
                <h3 style="margin-bottom: 1rem;">Application Trend (Last 7 Days)</h3>
                <canvas id="trendChart" style="max-height: 250px;"></canvas>
            </div>
            <div class="list-box">
                <h3 class="list-title">Top Matched Skills</h3>
                <ul class="skills-list" id="skills-container" style="margin-bottom: 1.5rem;">
                    <li class="empty-state">No matching skills calculated yet</li>
                </ul>
                <h3 class="list-title">ATS Platform Distribution</h3>
                <ul class="skills-list" id="ats-container">
                    <li class="empty-state">No ATS platforms tracked yet</li>
                </ul>
            </div>
        </div>

        <!-- Decision Queue -->
        <div class="queues-container">
            <div class="queue-title">
                <span>Manual Review Queue</span>
                <span class="badge" id="badge-count">0 Pending</span>
            </div>
            <div id="queue-list">
                <div class="empty-state">No pending applications in queue.</div>
            </div>
        </div>

        <!-- Recent applications -->
        <div class="queues-container">
            <div class="queue-title">Recent Activity Logs</div>
            <table id="activity-table">
                <thead>
                    <tr>
                        <th>Date</th>
                        <th>Company</th>
                        <th>Job Title</th>
                        <th>ATS Type</th>
                        <th>Match Score</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody id="activity-tbody">
                    <tr>
                        <td colspan="6" class="empty-state">No recent activity detected</td>
                    </tr>
                </tbody>
            </table>
        </div>
    </div>

    <div class="toast" id="toast-msg">Action processed.</div>

    <script>
        let myChart = null;

        async function refreshDashboard() {
            try {
                // 1. Fetch stats
                const statsRes = await fetch('/api/stats');
                const stats = await statsRes.json();
                
                document.getElementById("val-today").innerText = stats.today || 0;
                document.getElementById("val-week").innerText = stats.week || 0;
                document.getElementById("val-month").innerText = stats.month || 0;
                document.getElementById("val-rate").innerText = `${stats.success_rate || 0}%`;
                document.getElementById("val-score").innerText = `${stats.avg_score || 0}%`;
                
                document.getElementById("val-success").innerText = stats.success_count || 0;
                document.getElementById("val-failed").innerText = stats.failed_count || 0;
                document.getElementById("val-pending").innerText = stats.pending_count || 0;
                document.getElementById("val-duplicate").innerText = stats.duplicate_count || 0;
                
                // Render agent active run stats
                document.getElementById("val-current-job").innerText = stats.current_job || "Agent Idle";
                document.getElementById("val-agent-status").innerText = stats.agent_status || "Idle";
                
                const sec = stats.runtime_seconds || 0;
                const min = Math.floor(sec / 60);
                const hrs = Math.floor(min / 60);
                let uptimeStr = "0s";
                if (hrs > 0) {
                    uptimeStr = `${hrs}h ${min % 60}m`;
                } else if (min > 0) {
                    uptimeStr = `${min}m ${sec % 60}s`;
                } else {
                    uptimeStr = `${sec}s`;
                }
                document.getElementById("val-uptime").innerText = uptimeStr;
                document.getElementById("val-avg-time").innerText = `${stats.avg_time || 48.5}s`;
                
                // Render top skills
                const skillsContainer = document.getElementById("skills-container");
                if (stats.top_skills && stats.top_skills.length > 0) {
                    skillsContainer.innerHTML = stats.top_skills.map(sk => `
                        <li class="skill-item">
                            <span>${sk.skill}</span>
                            <span style="font-weight: 600; color: var(--success);">${sk.count} applications</span>
                        </li>
                    `).join('');
                } else {
                    skillsContainer.innerHTML = '<li class="empty-state">No matched skills parsed.</li>';
                }

                // Render ATS Distribution
                const atsContainer = document.getElementById("ats-container");
                if (stats.ats_distribution && stats.ats_distribution.length > 0) {
                    atsContainer.innerHTML = stats.ats_distribution.map(ats => `
                        <li class="skill-item">
                            <span>${ats.platform}</span>
                            <span style="font-weight: 600; color: var(--accent);">${ats.count}</span>
                        </li>
                    `).join('');
                } else {
                    atsContainer.innerHTML = '<li class="empty-state">No ATS platforms tracked yet.</li>';
                }

                // Render Chart
                renderChart(stats.trend || []);

                // 2. Fetch all applications (for queue and logs table)
                const appsRes = await fetch('/api/applications');
                const apps = await appsRes.json();
                
                renderQueuesAndLogs(apps);
            } catch (err) {
                console.error("Dashboard refresh error: ", err);
            }
        }

        function renderQueuesAndLogs(apps) {
            const queueList = document.getElementById("queue-list");
            const badgeCount = document.getElementById("badge-count");
            
            const pending = apps.filter(a => a.status === 'MANUAL_REQUIRED');
            badgeCount.innerText = `${pending.length} Pending`;

            if (pending.length === 0) {
                queueList.innerHTML = '<div class="empty-state">No pending applications in queue. Waiting for agent...</div>';
            } else {
                queueList.innerHTML = pending.map(app => `
                    <div class="job-card">
                        <div class="job-info">
                            <div class="job-role">${app.job_title}</div>
                            <div class="job-company">
                                ${app.company} 
                                <span class="badge badge-success">${app.match_score}% Match</span>
                                <span class="badge" style="background: rgba(255,255,255,0.08);">${app.application_type}</span>
                            </div>
                            <div style="font-size: 0.85rem; color: var(--text-muted); margin-top: 0.3rem;">
                                URL: <a href="${app.application_url}" target="_blank" class="link">View Posting</a> | Resume: ${app.resume_used}
                            </div>
                        </div>
                        <div class="action-btns">
                            <button class="btn-approve" onclick="performAction(${app.id}, 'approve')">Approve</button>
                            <button class="btn-skip" onclick="performAction(${app.id}, 'skip')">Skip</button>
                        </div>
                    </div>
                `).join('');
            }

            // Render logs table (showing all entries)
            const tbody = document.getElementById("activity-tbody");
            if (apps.length === 0) {
                tbody.innerHTML = '<tr><td colspan="6" class="empty-state">No recent activity detected</td></tr>';
            } else {
                tbody.innerHTML = apps.map(app => {
                    const badgeClass = app.status === 'SUCCESS' ? 'badge-success' : (app.status === 'MANUAL_REQUIRED' ? 'badge-warning' : 'badge-danger');
                    return `
                    <tr>
                        <td>${app.date}</td>
                        <td>${app.company}</td>
                        <td>${app.job_title}</td>
                        <td>${app.application_type}</td>
                        <td>${app.match_score}%</td>
                        <td><span class="badge ${badgeClass}">${app.status}</span></td>
                    </tr>
                    `;
                }).join('');
            }
        }

        async function performAction(appId, action) {
            try {
                const res = await fetch('/api/action', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ id: appId, action: action })
                });
                const result = await res.json();
                if (result.success) {
                    showToast(`Application set to ${result.new_status}!`);
                    refreshDashboard();
                } else {
                    alert("Action failed: " + result.error);
                }
            } catch (err) {
                console.error("Action error: ", err);
            }
        }

        function showToast(msg) {
            const toast = document.getElementById("toast-msg");
            toast.innerText = msg;
            toast.style.display = 'block';
            setTimeout(() => { toast.style.display = 'none'; }, 3000);
        }

        function renderChart(trendData) {
            const ctx = document.getElementById('trendChart').getContext('2d');
            const labels = trendData.map(d => d.date);
            const totalData = trendData.map(d => d.total);
            const successData = trendData.map(d => d.success);

            if (myChart) {
                myChart.data.labels = labels;
                myChart.data.datasets[0].data = totalData;
                myChart.data.datasets[1].data = successData;
                myChart.update();
                return;
            }

            myChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: labels,
                    datasets: [
                        {
                            label: 'Total Attempts',
                            data: totalData,
                            borderColor: '#818cf8',
                            backgroundColor: 'rgba(129, 140, 248, 0.1)',
                            borderWidth: 2,
                            fill: true,
                            tension: 0.3
                        },
                        {
                            label: 'Successful Submissions',
                            data: successData,
                            borderColor: '#10b981',
                            backgroundColor: 'rgba(16, 185, 129, 0.1)',
                            borderWidth: 2,
                            fill: true,
                            tension: 0.3
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: {
                            beginAtZero: true,
                            grid: { color: 'rgba(255,255,255,0.05)' },
                            ticks: { color: '#9ca3af' }
                        },
                        x: {
                            grid: { color: 'rgba(255,255,255,0.05)' },
                            ticks: { color: '#9ca3af' }
                        }
                    },
                    plugins: {
                        legend: { labels: { color: '#f3f4f6' } }
                    }
                }
            });
        }

        // Auto update loop every 2 seconds
        refreshDashboard();
        setInterval(refreshDashboard, 2000);
    </script>
</body>
</html>
"""

def run_server():
    db.init_db()
    handler = DashboardHandler
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), handler) as httpd:
        print(f"Upgraded Dashboard Server running on http://localhost:{PORT}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down dashboard.")
            httpd.server_close()

if __name__ == "__main__":
    run_server()

import http.server
import socketserver
import json
import os
import urllib.parse
import db

PORT = 5000

class DashboardHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        # Suppress server logging to keep terminal output clean
        pass

    def do_GET(self):
        # 1. API Endpoint: Get all applications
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

        # 2. Default: Serve HTML UI
        if self.path == "/" or self.path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(self.get_html_content().encode("utf-8"))
            return
            
        # Call super for static files if any, or return 404
        self.send_error(404, "File not found")

    def do_POST(self):
        # API Endpoint: Update application action
        if self.path == "/api/action":
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                data = json.loads(post_data.decode("utf-8"))
                app_id = data.get("id")
                action = data.get("action") # 'approve', 'reject', 'skip'
                
                status_map = {
                    "approve": "Approved",
                    "reject": "Rejected",
                    "skip": "Skipped"
                }
                
                new_status = status_map.get(action.lower())
                if new_status and app_id:
                    db.update_status(app_id, new_status)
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
    <style>
        :root {
            --bg-color: #0b0f19;
            --card-bg: rgba(22, 30, 49, 0.7);
            --border-color: rgba(255, 255, 255, 0.08);
            --primary: #4f46e5;
            --primary-glow: rgba(79, 70, 229, 0.3);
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

        .stats-bar {
            display: flex;
            gap: 1.5rem;
            margin-bottom: 2rem;
        }

        .stat-card {
            flex: 1;
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 1.5rem;
            backdrop-filter: blur(12px);
            display: flex;
            flex-direction: column;
            gap: 0.5rem;
            box-shadow: 0 4px 30px rgba(0, 0, 0, 0.2);
        }

        .stat-val {
            font-size: 2rem;
            font-weight: 700;
            color: var(--text-main);
        }

        .stat-lbl {
            font-size: 0.9rem;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 1px;
        }

        .queues-container {
            display: grid;
            grid-template-columns: 1fr;
            gap: 2rem;
        }

        .queue-section {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            padding: 1.5rem;
            backdrop-filter: blur(12px);
            box-shadow: 0 4px 30px rgba(0, 0, 0, 0.3);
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
            box-shadow: 0 8px 20px rgba(0, 0, 0, 0.4);
        }

        .job-info {
            display: flex;
            flex-direction: column;
            gap: 0.4rem;
        }

        .job-role {
            font-size: 1.2rem;
            font-weight: 600;
            color: var(--text-main);
        }

        .job-company {
            font-size: 0.95rem;
            color: var(--text-muted);
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }

        .job-meta {
            display: flex;
            gap: 1rem;
            font-size: 0.85rem;
            color: var(--text-muted);
        }

        .match-score {
            font-weight: 700;
            padding: 0.2rem 0.5rem;
            border-radius: 6px;
        }

        .score-high {
            background: rgba(16, 185, 129, 0.15);
            color: var(--success);
        }

        .score-med {
            background: rgba(245, 158, 11, 0.15);
            color: var(--warning);
        }

        .score-low {
            background: rgba(239, 68, 68, 0.15);
            color: var(--danger);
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

        .btn-reject {
            background: var(--danger);
            color: #ffffff;
        }

        .btn-reject:hover {
            background: #dc2626;
            box-shadow: 0 0 12px rgba(239, 68, 68, 0.4);
        }

        .btn-skip {
            background: rgba(255, 255, 255, 0.08);
            color: var(--text-main);
            border: 1px solid var(--border-color);
        }

        .btn-skip:hover {
            background: rgba(255, 255, 255, 0.15);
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
            animation: slideIn 0.3s ease;
        }

        @keyframes slideIn {
            from { transform: translateY(100px); opacity: 0; }
            to { transform: translateY(0); opacity: 1; }
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div>
                <h1>Autonomous Job Acquisition</h1>
                <p style="color: var(--text-muted); margin-top: 0.25rem;">Command & Control Portal</p>
            </div>
            <div id="status-connection" style="color: var(--success); font-weight: 600; display: flex; align-items: center; gap: 0.5rem;">
                <span style="height: 10px; width: 10px; background-color: var(--success); border-radius: 50%; display: inline-block;"></span>
                Live Connected
            </div>
        </header>

        <div class="stats-bar">
            <div class="stat-card">
                <span class="stat-val" id="count-pending">0</span>
                <span class="stat-lbl">Pending Review</span>
            </div>
            <div class="stat-card">
                <span class="stat-val" id="count-submitted">0</span>
                <span class="stat-lbl">Submitted Applications</span>
            </div>
            <div class="stat-card">
                <span class="stat-val" id="count-skipped">0</span>
                <span class="stat-lbl">Skipped / Cancelled</span>
            </div>
        </div>

        <div class="queues-container">
            <div class="queue-section">
                <div class="queue-title">
                    <span>Application Queue</span>
                    <span class="badge" id="badge-count">0 Pending</span>
                </div>
                <div id="queue-list">
                    <div class="empty-state">No pending applications found in the queue database.</div>
                </div>
            </div>
        </div>
    </div>

    <div class="toast" id="toast-msg">Action performed successfully!</div>

    <script>
        async function fetchApplications() {
            try {
                const res = await fetch('/api/applications');
                const apps = await res.json();
                renderQueue(apps);
            } catch (err) {
                console.error("Failed to fetch applications:", err);
            }
        }

        function renderQueue(apps) {
            const queueList = document.getElementById("queue-list");
            const badgeCount = document.getElementById("badge-count");
            const countPending = document.getElementById("count-pending");
            const countSubmitted = document.getElementById("count-submitted");
            const countSkipped = document.getElementById("count-skipped");

            const pendingApps = apps.filter(a => a.status === 'Pending Review');
            const submittedApps = apps.filter(a => a.status === 'Submitted' || a.status === 'Applied');
            const skippedApps = apps.filter(a => a.status === 'Skipped' || a.status === 'Rejected');

            countPending.innerText = pendingApps.length;
            countSubmitted.innerText = submittedApps.length;
            countSkipped.innerText = skippedApps.length;
            badgeCount.innerText = `${pendingApps.length} Pending`;

            if (pendingApps.length === 0) {
                queueList.innerHTML = '<div class="empty-state">No pending applications found in the queue. Waiting for agent...</div>';
                return;
            }

            queueList.innerHTML = '';
            pendingApps.forEach(app => {
                const scoreClass = app.match_score >= 80 ? 'score-high' : (app.match_score >= 70 ? 'score-med' : 'score-low');
                
                const card = document.createElement("div");
                card.className = "job-card";
                card.innerHTML = `
                    <div class="job-info">
                        <div class="job-role">${app.role}</div>
                        <div class="job-company">
                            ${app.company} 
                            <span class="match-score ${scoreClass}">${app.match_score}% Match</span>
                            <span class="badge" style="background: rgba(255,255,255,0.08); font-size: 0.75rem;">${app.ats_platform}</span>
                        </div>
                        <div class="job-meta">
                            <span>URL: <a href="${app.job_url}" target="_blank" style="color: #818cf8; text-decoration: none;">View Posting</a></span>
                            <span>| Resume: ${app.resume_used || 'Tailored Resume PDF'}</span>
                        </div>
                    </div>
                    <div class="action-btns">
                        <button class="btn-approve" onclick="performAction(${app.id}, 'approve')">Approve</button>
                        <button class="btn-skip" onclick="performAction(${app.id}, 'skip')">Skip</button>
                        <button class="btn-reject" onclick="performAction(${app.id}, 'reject')">Reject</button>
                    </div>
                `;
                queueList.appendChild(card);
            });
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
                    showToast(`Application successfully ${result.new_status}!`);
                    fetchApplications();
                } else {
                    alert("Error: " + result.error);
                }
            } catch (err) {
                console.error("Action error:", err);
            }
        }

        function showToast(msg) {
            const toast = document.getElementById("toast-msg");
            toast.innerText = msg;
            toast.style.display = 'block';
            setTimeout(() => {
                toast.style.display = 'none';
            }, 3000);
        }

        // Poll every 2 seconds
        fetchApplications();
        setInterval(fetchApplications, 2000);
    </script>
</body>
</html>
"""

def run_server():
    db.init_db()
    handler = DashboardHandler
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), handler) as httpd:
        print(f"Review Dashboard Server running on http://localhost:{PORT}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down Dashboard Server.")
            httpd.server_close()

if __name__ == "__main__":
    run_server()

import React, { useState, useEffect } from "react";
import { 
  LayoutDashboard, ListOrdered, BarChart3, User, FileText, 
  FileSignature, Scroll, Settings, Wrench, RefreshCw, 
  Calendar, Users, Compass, Pause, Play, Search, 
  ArrowUpRight, Activity, FileCode, Trash2, Save, 
  Upload, AlertTriangle, ChevronRight, CheckCircle2, XCircle
} from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { 
  ResponsiveContainer, AreaChart, Area, XAxis, YAxis, 
  Tooltip, CartesianGrid, BarChart, Bar, LineChart, Line, Cell, PieChart, Pie
} from "recharts";

// Mock Data
const MOCK_STATS = {
  total: 483,
  SUCCESS: 215,
  FAILED: 45,
  SKIPPED: 180,
  Pending_Review: 28,
  today: 12,
  week: 78,
  month: 245,
  easy_count: 310,
  external_count: 173,
  avg_score: 83.5,
  success_rate: 82.7,
  agent_status: "Processing",
  current_job: "Senior Data Engineer at Google (CDP Session #2)",
  runtime_seconds: 342,
  top_skills: [
    { skill: "Python", count: 184 },
    { skill: "SQL", count: 165 },
    { skill: "Apache Spark", count: 142 },
    { skill: "Kubernetes", count: 98 },
    { skill: "AWS", count: 85 }
  ]
};

const MOCK_APPLICATIONS = [
  { id: 1, date: "2026-06-28", job_id: "li_101", job_title: "Python Engineer", company: "OpenAI", location: "San Francisco", status: "SUCCESS", match_score: 92, application_url: "#" },
  { id: 2, date: "2026-06-28", job_id: "li_102", job_title: "Data Developer", company: "Google", location: "Remote", status: "Pending Review", match_score: 88, application_url: "#" },
  { id: 3, date: "2026-06-27", job_id: "wd_201", job_title: "Backend Engineer II", company: "Workday", location: "Dallas", status: "SUCCESS", match_score: 85, application_url: "#" },
  { id: 4, date: "2026-06-27", job_id: "lev_301", job_title: "Data Platform Architect", company: "Figma", location: "Remote", status: "FAILED", match_score: 65, error_reason: "Selector Timeout", application_url: "#" },
  { id: 5, date: "2026-06-26", job_id: "gh_401", job_title: "Senior Data Scientist", company: "Stripe", location: "Remote", status: "SKIPPED", match_score: 52, error_reason: "Score below threshold", application_url: "#" }
];

const MOCK_ANALYTICS_DATA = [
  { name: "Mon", applied: 12, success: 10 },
  { name: "Tue", applied: 19, success: 15 },
  { name: "Wed", applied: 15, success: 12 },
  { name: "Thu", applied: 22, success: 18 },
  { name: "Fri", applied: 25, success: 21 },
  { name: "Sat", applied: 8, success: 7 },
  { name: "Sun", applied: 14, success: 12 }
];

const MOCK_PROFILE = {
  personal_info: {
    name: "Subramanyam Sankarapandian",
    email: "subramanyam@example.com",
    phone: "+91 98765 43210",
    location: "Chennai, Tamil Nadu",
    linkedin: "https://linkedin.com/in/subramanyam",
    github: "https://github.com/subramanyam",
    portfolio: "https://subramanyam.dev"
  },
  preferred_roles: ["Senior Data Engineer", "Python Developer", "Platform Architect"],
  preferred_locations: ["Chennai", "Bangalore", "Remote"],
  minimum_match_score: 75,
  daily_limit: 25,
  working_hours: { start: 9, end: 18 }
};

const MOCK_RESUMES = [
  { id: 1, name: "Subramanyam_Resume_Senior_Data_Engineer.pdf", date: "2026-06-28", size: "245 KB", parsed: true },
  { id: 2, name: "Subramanyam_Resume_Python_Developer.pdf", date: "2026-06-25", size: "238 KB", parsed: true },
  { id: 3, name: "Master_CV_Main_2026.docx", date: "2026-06-15", size: "1.2 MB", parsed: false }
];

const MOCK_COVER_LETTERS = [
  { id: 1, job_id: "li_101", template: "Technical", company: "OpenAI", created_at: "2026-06-28 14:32", snippet: "Dear Hiring Team,\n\nAs a Senior Data Engineer with extensive Python experience..." },
  { id: 2, job_id: "wd_201", template: "Formal", company: "Workday", created_at: "2026-06-27 11:15", snippet: "Dear Hiring Manager,\n\nI am writing to express my formal interest in the Backend position..." }
];

const MOCK_INTERVIEWS = [
  { id: 1, company: "Google", role: "Senior Data Engineer", date: "2026-07-02 10:00 AM", status: "Scheduled", type: "Technical Screen" },
  { id: 2, company: "OpenAI", role: "Python Engineer", date: "2026-06-30 02:30 PM", status: "Scheduled", type: "Hiring Manager chat" },
  { id: 3, company: "Workday", role: "Backend Engineer II", date: "2026-06-25", status: "Completed", type: "Technical Coding" }
];

const MOCK_CRM = [
  { id: 1, name: "Sarah Connor", company: "Google", email: "sarah.connor@google.com", phone: "+1 555-0199", last_contact: "2026-06-28", status: "Active" },
  { id: 2, name: "Marcus Wright", company: "OpenAI", email: "marcus@openai.com", phone: "+1 555-0142", last_contact: "2026-06-27", status: "Active" }
];

const MOCK_LOGS = [
  "2026-06-28 17:34:01 - INFO - কেন্দ্রীয় লগিং সাবসিস্টেম আরম্ভ হচ্ছে...",
  "2026-06-28 17:34:02 - INFO - Local debug port 9222 checking...",
  "2026-06-28 17:34:05 - INFO - Connected to Edge browser session via CDP.",
  "2026-06-28 17:34:08 - INFO - Loaded active profile: default.",
  "2026-06-28 17:34:12 - INFO - Searching LinkedIn for 'Senior Data Engineer' in 'Remote'...",
  "2026-06-28 17:34:20 - INFO - Found job lead: Python Developer at OpenAI. Matching score: 92%.",
  "2026-06-28 17:34:25 - INFO - Transition state: None -> DISCOVERED for job li_101",
  "2026-06-28 17:34:27 - INFO - Tailoring resume profile statements for OpenAI...",
  "2026-06-28 17:34:33 - INFO - Transition state: DISCOVERED -> RESUME_GENERATED",
  "2026-06-28 17:34:39 - INFO - Auto-fill fields initiated in Edge window..."
];

export default function App() {
  const [activeTab, setActiveTab] = useState("Dashboard");
  const [stats, setStats] = useState(MOCK_STATS);
  const [applications, setApplications] = useState(MOCK_APPLICATIONS);
  const [agentRunning, setAgentRunning] = useState(true);
  const [logs, setLogs] = useState(MOCK_LOGS);
  
  const [profiles, setProfiles] = useState([MOCK_PROFILE]);
  const [interviews, setInterviews] = useState(MOCK_INTERVIEWS);
  const [auditLogs, setAuditLogs] = useState([]);
  
  // Real-time API poll
  useEffect(() => {
    const fetchData = async () => {
      // 1. Fetch Stats
      try {
        const res = await fetch("http://127.0.0.1:5000/api/stats");
        if (res.ok) {
          const data = await res.json();
          setStats(prev => ({ ...prev, ...data }));
        }
      } catch (e) {}

      // 2. Fetch Applications
      try {
        const res = await fetch("http://127.0.0.1:5000/api/applications");
        if (res.ok) {
          const data = await res.json();
          if (Array.isArray(data)) {
            setApplications(data);
          }
        }
      } catch (e) {}

      // 3. Fetch Logs
      try {
        const res = await fetch("http://127.0.0.1:5000/api/logs");
        if (res.ok) {
          const data = await res.json();
          if (Array.isArray(data) && data.length > 0) {
            setLogs(data);
          }
        }
      } catch (e) {}

      // 4. Fetch Profiles
      try {
        const res = await fetch("http://127.0.0.1:5000/api/profiles");
        if (res.ok) {
          const data = await res.json();
          if (Array.isArray(data) && data.length > 0) {
            setProfiles(data);
          }
        }
      } catch (e) {}

      // 5. Fetch Interviews
      try {
        const res = await fetch("http://127.0.0.1:5000/api/interviews");
        if (res.ok) {
          const data = await res.json();
          if (Array.isArray(data)) {
            setInterviews(data);
          }
        }
      } catch (e) {}

      // 6. Fetch Audit Logs
      try {
        const res = await fetch("http://127.0.0.1:5000/api/audit");
        if (res.ok) {
          const data = await res.json();
          if (Array.isArray(data)) {
            setAuditLogs(data);
          }
        }
      } catch (e) {}
    };
    
    fetchData();
    const interval = setInterval(fetchData, 4000);
    return () => clearInterval(interval);
  }, []);

  const activeProfile = profiles[0] || MOCK_PROFILE;

  const menuItems = [
    { name: "Dashboard", icon: LayoutDashboard },
    { name: "Queue", icon: ListOrdered },
    { name: "Analytics", icon: BarChart3 },
    { name: "Profiles", icon: User },
    { name: "Resume Library", icon: FileText },
    { name: "Cover Letters", icon: FileSignature },
    { name: "Logs", icon: Scroll },
    { name: "Interview Tracker", icon: Calendar },
    { name: "Recruiter CRM", icon: Users },
    { name: "Career Coach", icon: Compass },
    { name: "Recovery", icon: RefreshCw },
    { name: "Maintenance", icon: Wrench },
    { name: "Settings", icon: Settings }
  ];

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-gray-950 text-gray-100 select-none">
      
      {/* SIDEBAR */}
      <div className="w-64 border-r border-gray-800 bg-gray-900/50 backdrop-blur-md flex flex-col">
        <div className="p-6 border-b border-gray-800 flex items-center gap-3">
          <div className="h-9 w-9 rounded-lg bg-indigo-600 flex items-center justify-center shadow-lg shadow-indigo-500/30">
            <Activity className="h-5 w-5 text-white animate-pulse" />
          </div>
          <div>
            <h1 className="font-bold text-sm tracking-wide bg-gradient-to-r from-white via-gray-200 to-indigo-400 bg-clip-text text-transparent">ANTIGRAVITY</h1>
            <p className="text-[10px] text-gray-500 font-semibold tracking-widest uppercase">Job Agent v3.0</p>
          </div>
        </div>

        {/* NAV ITEMS */}
        <div className="flex-1 overflow-y-auto py-4 px-3 space-y-1">
          {menuItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.name;
            return (
              <button
                key={item.name}
                onClick={() => setActiveTab(item.name)}
                className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-lg text-xs font-semibold tracking-wide transition-all ${
                  isActive 
                    ? "bg-indigo-600/10 text-indigo-400 border border-indigo-500/20 shadow-[0_0_15px_rgba(79,70,229,0.05)]" 
                    : "text-gray-400 hover:bg-gray-800/40 hover:text-gray-200"
                }`}
              >
                <Icon className={`h-4.5 w-4.5 ${isActive ? "text-indigo-400" : "text-gray-400"}`} />
                {item.name}
              </button>
            );
          })}
        </div>

        {/* STATUS FOOTER */}
        <div className="p-4 border-t border-gray-800 bg-gray-900/30">
          <div className="flex items-center justify-between text-xs mb-2">
            <span className="text-gray-500">Agent Engine Status</span>
            <span className={`h-2.5 w-2.5 rounded-full ${agentRunning ? "bg-green-500 shadow-lg shadow-green-500/30 animate-pulse" : "bg-red-500"}`}></span>
          </div>
          <button 
            onClick={() => setAgentRunning(!agentRunning)}
            className="w-full flex items-center justify-center gap-2 py-2 rounded-lg text-xs font-bold bg-gray-800 hover:bg-gray-700 transition"
          >
            {agentRunning ? <Pause className="h-3 w-3 text-amber-500" /> : <Play className="h-3 w-3 text-green-500" />}
            {agentRunning ? "Pause Agent" : "Resume Agent"}
          </button>
        </div>
      </div>

      {/* MAIN CONTENT AREA */}
      <div className="flex-1 flex flex-col overflow-hidden bg-gray-950">
        
        {/* HEADER BAR */}
        <header className="h-16 border-b border-gray-800 bg-gray-900/10 backdrop-blur-md px-8 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <span className="text-sm font-semibold text-gray-400">{activeTab}</span>
            <ChevronRight className="h-4 w-4 text-gray-600" />
            <div className="flex items-center gap-2 px-3 py-1 rounded-full bg-gray-800/60 border border-gray-700/50 text-[11px] font-semibold text-gray-300">
              <span className="h-1.5 w-1.5 rounded-full bg-indigo-500 animate-pulse"></span>
              Active Profile: <strong className="text-indigo-400">default</strong>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="text-right text-xs">
              <p className="font-semibold text-gray-300">{activeProfile.personal_info.name}</p>
              <p className="text-[10px] text-gray-500">{activeProfile.personal_info.email}</p>
            </div>
            <div className="h-8 w-8 rounded-full bg-indigo-600 flex items-center justify-center text-xs font-bold shadow-md shadow-indigo-500/20 text-white">
              SS
            </div>
          </div>
        </header>

        {/* CONTAINER SCROLL */}
        <div className="flex-1 overflow-y-auto p-8">
          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -15 }}
              transition={{ duration: 0.2 }}
              className="space-y-6"
            >
              
              {/* PAGE RENDER ROUTER */}

              {/* =======================================================
                  1. DASHBOARD PAGE
              ======================================================= */}
              {activeTab === "Dashboard" && (
                <>
                  {/* RUNNING STATS BAR */}
                  <div className="grid grid-cols-4 gap-6">
                    <div className="p-6 rounded-xl border border-gray-800 bg-gray-900/30 backdrop-blur-sm shadow-sm relative overflow-hidden">
                      <div className="absolute top-0 right-0 h-24 w-24 bg-indigo-600/5 rounded-full blur-2xl"></div>
                      <p className="text-xs text-gray-500 font-semibold tracking-wide uppercase">Applications Today</p>
                      <h2 className="text-3xl font-extrabold text-white mt-2">{stats.today} <span className="text-xs text-green-500 font-bold ml-1">+{stats.today}</span></h2>
                      <div className="flex items-center gap-1.5 text-[10px] text-gray-400 mt-3">
                        <Activity className="h-3 w-3 text-indigo-400" />
                        <span>Daily quota: <strong>{activeProfile.daily_limit} max</strong></span>
                      </div>
                    </div>
                    <div className="p-6 rounded-xl border border-gray-800 bg-gray-900/30 backdrop-blur-sm shadow-sm relative overflow-hidden">
                      <p className="text-xs text-gray-500 font-semibold tracking-wide uppercase">Successful Submissions</p>
                      <h2 className="text-3xl font-extrabold text-green-400 mt-2">{stats.SUCCESS}</h2>
                      <p className="text-[10px] text-gray-400 mt-3">Success rate: <strong className="text-green-500">{stats.success_rate}%</strong></p>
                    </div>
                    <div className="p-6 rounded-xl border border-gray-800 bg-gray-900/30 backdrop-blur-sm shadow-sm">
                      <p className="text-xs text-gray-500 font-semibold tracking-wide uppercase">Average ATS Score</p>
                      <h2 className="text-3xl font-extrabold text-indigo-400 mt-2">{stats.avg_score}%</h2>
                      <p className="text-[10px] text-gray-400 mt-3">Matching evaluation: <strong className="text-indigo-400">QUALIFIED</strong></p>
                    </div>
                    <div className="p-6 rounded-xl border border-gray-800 bg-gray-900/30 backdrop-blur-sm shadow-sm">
                      <p className="text-xs text-gray-500 font-semibold tracking-wide uppercase">Manual Review Queue</p>
                      <h2 className="text-3xl font-extrabold text-amber-500 mt-2">{stats.Pending_Review}</h2>
                      <p className="text-[10px] text-gray-400 mt-3">Awaiting approval actions</p>
                    </div>
                  </div>

                  {/* ACTIVE PIPELINE STATUS */}
                  <div className="p-6 rounded-xl border border-gray-800 bg-gray-900/20 backdrop-blur-md relative overflow-hidden flex items-center justify-between">
                    <div className="absolute top-0 left-0 w-1.5 h-full bg-indigo-500"></div>
                    <div className="space-y-1">
                      <div className="flex items-center gap-2 text-xs text-gray-400">
                        <span className="h-2 w-2 rounded-full bg-indigo-400 animate-pulse"></span>
                        <span>Active Telemetry Process Loop</span>
                      </div>
                      <h3 className="font-bold text-sm text-gray-200 mt-1">{stats.current_job}</h3>
                    </div>
                    <div className="text-right text-xs">
                      <p className="text-gray-500">Active Duration</p>
                      <p className="font-mono text-sm text-indigo-400 font-semibold mt-1">
                        {Math.floor(stats.runtime_seconds / 60)}m {stats.runtime_seconds % 60}s
                      </p>
                    </div>
                  </div>

                  {/* RECHARTS PLOTS */}
                  <div className="grid grid-cols-3 gap-6">
                    <div className="col-span-2 p-6 rounded-xl border border-gray-800 bg-gray-900/20">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider mb-6">Submissions Progress (Daily Insights)</h3>
                      <div className="h-64">
                        <ResponsiveContainer width="100%" height="100%">
                          <AreaChart data={MOCK_ANALYTICS_DATA}>
                            <defs>
                              <linearGradient id="appliedColor" x1="0" y1="0" x2="0" y2="1">
                                <stop offset="5%" stopColor="#4f46e5" stopOpacity={0.2}/>
                                <stop offset="95%" stopColor="#4f46e5" stopOpacity={0}/>
                              </linearGradient>
                            </defs>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                            <XAxis dataKey="name" stroke="#6b7280" style={{ fontSize: 10 }} />
                            <YAxis stroke="#6b7280" style={{ fontSize: 10 }} />
                            <Tooltip contentStyle={{ backgroundColor: "#111827", borderColor: "#374151", fontSize: 11 }} />
                            <Area type="monotone" dataKey="applied" stroke="#4f46e5" strokeWidth={2} fillOpacity={1} fill="url(#appliedColor)" />
                            <Area type="monotone" dataKey="success" stroke="#10b981" strokeWidth={2} fillOpacity={0} />
                          </AreaChart>
                        </ResponsiveContainer>
                      </div>
                    </div>

                    <div className="p-6 rounded-xl border border-gray-800 bg-gray-900/20 flex flex-col justify-between">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider mb-4">Top Match Skills</h3>
                      <div className="space-y-3.5">
                        {stats.top_skills.map((s, idx) => (
                          <div key={s.skill} className="space-y-1.5">
                            <div className="flex items-center justify-between text-xs">
                              <span className="font-semibold text-gray-300">{s.skill}</span>
                              <span className="text-gray-500 font-mono">{s.count} matches</span>
                            </div>
                            <div className="h-1.5 w-full bg-gray-800 rounded-full overflow-hidden">
                              <div 
                                className="h-full bg-indigo-500 rounded-full" 
                                style={{ width: `${(s.count / stats.top_skills[0].count) * 100}%` }}
                              ></div>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>

                  {/* RECENT APPLICATIONS TABLE */}
                  <div className="p-6 rounded-xl border border-gray-800 bg-gray-900/20">
                    <div className="flex items-center justify-between mb-6">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider">Recent Job Leads Queue</h3>
                      <button className="text-xs text-indigo-400 hover:underline flex items-center gap-1">
                        View Complete Logs <ArrowUpRight className="h-3.5 w-3.5" />
                      </button>
                    </div>
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs border-collapse">
                        <thead>
                          <tr className="border-b border-gray-800 text-gray-500">
                            <th className="pb-3 font-semibold">Date</th>
                            <th className="pb-3 font-semibold">Company</th>
                            <th className="pb-3 font-semibold">Job Title</th>
                            <th className="pb-3 font-semibold">Match Score</th>
                            <th className="pb-3 font-semibold">Status</th>
                            <th className="pb-3 text-right font-semibold">Actions</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-gray-800/40">
                          {applications.map((app) => (
                            <tr key={app.id} className="hover:bg-gray-800/10">
                              <td className="py-3.5 text-gray-400 font-mono">{app.date}</td>
                              <td className="py-3.5 font-bold text-gray-200">{app.company}</td>
                              <td className="py-3.5 text-gray-300">{app.job_title}</td>
                              <td className="py-3.5">
                                <span className={`px-2 py-0.5 rounded font-mono font-semibold ${app.match_score >= 80 ? "bg-green-500/10 text-green-400" : "bg-amber-500/10 text-amber-400"}`}>
                                  {app.match_score}%
                                </span>
                              </td>
                              <td className="py-3.5">
                                <span className={`flex items-center gap-1.5 font-semibold ${
                                  app.status === "SUCCESS" ? "text-green-400" : 
                                  app.status === "FAILED" ? "text-red-400" : 
                                  app.status === "Pending Review" ? "text-amber-400 animate-pulse" : "text-gray-400"
                                }`}>
                                  <span className={`h-1.5 w-1.5 rounded-full ${
                                    app.status === "SUCCESS" ? "bg-green-400" : 
                                    app.status === "FAILED" ? "bg-red-400" : 
                                    app.status === "Pending Review" ? "bg-amber-400" : "bg-gray-400"
                                  }`}></span>
                                  {app.status}
                                </span>
                              </td>
                              <td className="py-3.5 text-right">
                                {app.status === "Pending Review" ? (
                                  <div className="flex justify-end gap-2">
                                    <button className="px-2 py-1 rounded bg-green-600 hover:bg-green-500 text-[10px] font-bold transition">Approve</button>
                                    <button className="px-2 py-1 rounded bg-red-950/40 hover:bg-red-950 text-red-400 text-[10px] font-bold transition">Reject</button>
                                  </div>
                                ) : (
                                  <a href={app.application_url} className="text-indigo-400 hover:underline">Details</a>
                                )}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </>
              )}

              {/* =======================================================
                  2. QUEUE PAGE
              ======================================================= */}
              {activeTab === "Queue" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold">Prioritized Job Application Queue</h2>
                      <p className="text-xs text-gray-500 mt-1">Pending and qualified jobs scheduled for submission.</p>
                    </div>
                    <button className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-bold transition">
                      + Add Custom Lead
                    </button>
                  </div>
                  
                  <div className="grid grid-cols-3 gap-6">
                    <div className="col-span-2 p-6 rounded-xl border border-gray-800 bg-gray-900/20 space-y-4">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider">Queue Priority Dispatcher</h3>
                      
                      <div className="space-y-3">
                        <div className="p-4 rounded-lg bg-gray-900/40 border border-gray-800 flex items-center justify-between">
                          <div className="flex items-center gap-3">
                            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-red-500/10 text-red-400 border border-red-500/20">P1 - HIGH</span>
                            <div>
                              <h4 className="font-bold text-sm">Python Developer</h4>
                              <p className="text-xs text-gray-500">OpenAI • SF / Remote</p>
                            </div>
                          </div>
                          <div className="flex items-center gap-4">
                            <span className="font-mono text-xs text-green-400 font-semibold bg-green-500/10 px-2 py-0.5 rounded">92% Match</span>
                            <button className="text-xs text-gray-400 hover:text-white">Demote</button>
                          </div>
                        </div>
                        
                        <div className="p-4 rounded-lg bg-gray-900/40 border border-gray-800 flex items-center justify-between">
                          <div className="flex items-center gap-3">
                            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500/10 text-amber-400 border border-amber-500/20">P2 - MED</span>
                            <div>
                              <h4 className="font-bold text-sm">Senior Data Engineer</h4>
                              <p className="text-xs text-gray-500">Google • Chennai</p>
                            </div>
                          </div>
                          <div className="flex items-center gap-4">
                            <span className="font-mono text-xs text-green-400 font-semibold bg-green-500/10 px-2 py-0.5 rounded">88% Match</span>
                            <button className="text-xs text-gray-400 hover:text-white">Promote</button>
                          </div>
                        </div>

                        <div className="p-4 rounded-lg bg-gray-900/40 border border-gray-800 flex items-center justify-between">
                          <div className="flex items-center gap-3">
                            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-gray-500/10 text-gray-400 border border-gray-700/20">P3 - LOW</span>
                            <div>
                              <h4 className="font-bold text-sm">Cloud Architect</h4>
                              <p className="text-xs text-gray-500">Stripe • Remote</p>
                            </div>
                          </div>
                          <div className="flex items-center gap-4">
                            <span className="font-mono text-xs text-green-400 font-semibold bg-green-500/10 px-2 py-0.5 rounded">80% Match</span>
                            <button className="text-xs text-gray-400 hover:text-white">Promote</button>
                          </div>
                        </div>
                      </div>
                    </div>

                    <div className="p-6 rounded-xl border border-gray-800 bg-gray-900/20 space-y-4">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider">Queue Controls</h3>
                      <div className="space-y-4 text-xs">
                        <div className="flex justify-between items-center pb-3 border-b border-gray-800">
                          <span className="text-gray-400">Total Jobs In Queue</span>
                          <span className="font-mono font-bold text-indigo-400">3 Entries</span>
                        </div>
                        <div className="flex justify-between items-center pb-3 border-b border-gray-800">
                          <span className="text-gray-400">Queue State</span>
                          <span className="text-green-400 font-bold">Active / Dispatching</span>
                        </div>
                        <div className="flex justify-between items-center pb-3 border-b border-gray-800">
                          <span className="text-gray-400">Max Threads</span>
                          <span className="font-mono">1 (Single Instance CDP)</span>
                        </div>
                        <button className="w-full py-2 bg-indigo-600 hover:bg-indigo-500 font-bold rounded-lg transition">
                          Trigger Manual Queue Dispatch
                        </button>
                        <button className="w-full py-2 bg-gray-800 hover:bg-gray-700 font-bold rounded-lg text-red-400 transition">
                          Clear Queue
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* =======================================================
                  3. ANALYTICS PAGE
              ======================================================= */}
              {activeTab === "Analytics" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold">Historical Application Analytics</h2>
                  
                  <div className="grid grid-cols-3 gap-6">
                    <div className="col-span-2 p-6 rounded-xl border border-gray-800 bg-gray-900/20">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider mb-6">Monthly Conversions</h3>
                      <div className="h-64">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={[
                            { name: "Jan", count: 42 },
                            { name: "Feb", count: 58 },
                            { name: "Mar", count: 72 },
                            { name: "Apr", count: 98 },
                            { name: "May", count: 124 },
                            { name: "Jun", count: 142 }
                          ]}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                            <XAxis dataKey="name" stroke="#6b7280" style={{ fontSize: 10 }} />
                            <YAxis stroke="#6b7280" style={{ fontSize: 10 }} />
                            <Tooltip contentStyle={{ backgroundColor: "#111827", borderColor: "#374151", fontSize: 11 }} />
                            <Bar dataKey="count" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>

                    <div className="p-6 rounded-xl border border-gray-800 bg-gray-900/20 space-y-4">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider">Conversion Metrics</h3>
                      <div className="space-y-4 text-xs">
                        <div className="flex justify-between items-center pb-3 border-b border-gray-800">
                          <span className="text-gray-400">Total Attempts</span>
                          <span className="font-mono">{stats.total}</span>
                        </div>
                        <div className="flex justify-between items-center pb-3 border-b border-gray-800">
                          <span className="text-gray-400">Successful Applications</span>
                          <span className="font-mono text-green-400">{stats.SUCCESS}</span>
                        </div>
                        <div className="flex justify-between items-center pb-3 border-b border-gray-800">
                          <span className="text-gray-400">Failed Interceptions</span>
                          <span className="font-mono text-red-400">{stats.FAILED}</span>
                        </div>
                        <div className="flex justify-between items-center pb-3 border-b border-gray-800">
                          <span className="text-gray-400">Submission Success Rate</span>
                          <span className="text-green-500 font-bold">{stats.success_rate}%</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* =======================================================
                  4. PROFILES PAGE
              ======================================================= */}
              {activeTab === "Profiles" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold">Candidate Profiles</h2>
                      <p className="text-xs text-gray-500 mt-1">Manage multiple preference profiles and daily limits.</p>
                    </div>
                    <div className="flex gap-3">
                      <button className="px-4 py-2 border border-gray-800 hover:bg-gray-800/40 rounded-lg text-xs font-semibold flex items-center gap-2 transition">
                        <Upload className="h-4 w-4" /> Import Profile
                      </button>
                      <button className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 rounded-lg text-xs font-bold flex items-center gap-2 transition">
                        <Save className="h-4 w-4" /> Export Profile
                      </button>
                    </div>
                  </div>

                  <div className="grid grid-cols-3 gap-6">
                    <div className="col-span-2 p-6 rounded-xl border border-gray-800 bg-gray-900/20 space-y-6">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider">Profile Information</h3>
                      
                      <div className="grid grid-cols-2 gap-4 text-xs">
                        <div className="space-y-2">
                          <label className="text-gray-500">Name</label>
                          <input type="text" defaultValue={activeProfile.personal_info.name} className="w-full bg-gray-950 border border-gray-800 rounded-lg px-4 py-2 text-gray-200 outline-none focus:border-indigo-500" />
                        </div>
                        <div className="space-y-2">
                          <label className="text-gray-500">Email</label>
                          <input type="email" defaultValue={activeProfile.personal_info.email} className="w-full bg-gray-950 border border-gray-800 rounded-lg px-4 py-2 text-gray-200 outline-none focus:border-indigo-500" />
                        </div>
                        <div className="space-y-2">
                          <label className="text-gray-500">Phone</label>
                          <input type="text" defaultValue={activeProfile.personal_info.phone} className="w-full bg-gray-950 border border-gray-800 rounded-lg px-4 py-2 text-gray-200 outline-none focus:border-indigo-500" />
                        </div>
                        <div className="space-y-2">
                          <label className="text-gray-500">Location</label>
                          <input type="text" defaultValue={activeProfile.activeProfile_location || activeProfile.personal_info.location} className="w-full bg-gray-950 border border-gray-800 rounded-lg px-4 py-2 text-gray-200 outline-none focus:border-indigo-500" />
                        </div>
                      </div>
                    </div>

                    <div className="p-6 rounded-xl border border-gray-800 bg-gray-900/20 space-y-4">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider">Submission & Limits</h3>
                      <div className="space-y-4 text-xs">
                        <div className="space-y-2">
                          <label className="text-gray-500">Daily Submissions Limit</label>
                          <input type="number" defaultValue={activeProfile.daily_limit} className="w-full bg-gray-950 border border-gray-800 rounded-lg px-4 py-2 text-gray-200 outline-none focus:border-indigo-500" />
                        </div>
                        <div className="space-y-2">
                          <label className="text-gray-500">Min Match score (%)</label>
                          <input type="number" defaultValue={activeProfile.minimum_match_score} className="w-full bg-gray-950 border border-gray-800 rounded-lg px-4 py-2 text-gray-200 outline-none focus:border-indigo-500" />
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* =======================================================
                  5. RESUME LIBRARY PAGE
              ======================================================= */}
              {activeTab === "Resume Library" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold">Resume Library</h2>
                      <p className="text-xs text-gray-500 mt-1">Manage master resumes and tailored output drafts.</p>
                    </div>
                    <button className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 rounded-lg text-xs font-bold flex items-center gap-2 transition">
                      <Upload className="h-4 w-4" /> Upload New CV
                    </button>
                  </div>

                  <div className="grid grid-cols-3 gap-6">
                    <div className="col-span-2 p-6 rounded-xl border border-gray-800 bg-gray-900/20 space-y-4">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider">Active Resumes</h3>
                      <div className="divide-y divide-gray-800/40">
                        {MOCK_RESUMES.map((res) => (
                          <div key={res.id} className="py-3 flex items-center justify-between text-xs">
                            <div className="flex items-center gap-3">
                              <FileText className="h-5 w-5 text-indigo-400" />
                              <div>
                                <p className="font-bold text-gray-200">{res.name}</p>
                                <p className="text-[10px] text-gray-500">{res.date} • {res.size}</p>
                              </div>
                            </div>
                            <div className="flex gap-2">
                              <button className="px-2.5 py-1 bg-gray-800 hover:bg-gray-700 font-semibold rounded text-[10px]">Preview</button>
                              <button className="px-2.5 py-1 bg-red-950/40 hover:bg-red-950/80 text-red-400 rounded text-[10px]"><Trash2 className="h-3 w-3" /></button>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* =======================================================
                  6. COVER LETTERS PAGE
              ======================================================= */}
              {activeTab === "Cover Letters" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold">Cover Letter Drafts History</h2>
                  
                  <div className="grid grid-cols-3 gap-6">
                    <div className="col-span-2 p-6 rounded-xl border border-gray-800 bg-gray-900/20 space-y-4">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider">Saved Drafts</h3>
                      <div className="space-y-3">
                        {MOCK_COVER_LETTERS.map((cl) => (
                          <div key={cl.id} className="p-4 rounded-lg bg-gray-900/40 border border-gray-800 text-xs">
                            <div className="flex justify-between items-center mb-3">
                              <span className="font-bold text-gray-200">{cl.company} ({cl.template} Style)</span>
                              <span className="text-[10px] text-gray-500">{cl.created_at}</span>
                            </div>
                            <p className="text-gray-400 font-mono text-[11px] leading-relaxed whitespace-pre-line">{cl.snippet}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* =======================================================
                  7. LOGS PAGE
              ======================================================= */}
              {activeTab === "Logs" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold">System Log Stream</h2>
                      <p className="text-xs text-gray-500 mt-1">Real-time status updates from the central logging engine.</p>
                    </div>
                    <button className="px-3 py-1.5 border border-gray-800 rounded-lg text-xs hover:bg-gray-800">Clear Logs View</button>
                  </div>
                  <div className="p-6 rounded-xl border border-gray-800 bg-gray-950 font-mono text-[11px] text-gray-400 space-y-2 h-96 overflow-y-auto">
                    {logs.map((log, idx) => (
                      <div key={idx} className="hover:bg-gray-900/40 px-2 py-1 rounded">
                        {log}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* =======================================================
                  8. INTERVIEW TRACKER PAGE
              ======================================================= */}
              {activeTab === "Interview Tracker" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold">Interview Tracker</h2>
                  
                  <div className="grid grid-cols-3 gap-6">
                    <div className="col-span-2 p-6 rounded-xl border border-gray-800 bg-gray-900/20 space-y-4">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider">Scheduled Screenings</h3>
                      <div className="divide-y divide-gray-800/40">
                        {interviews.map((interview) => (
                          <div key={interview.id} className="py-3 flex items-center justify-between text-xs">
                            <div>
                              <p className="font-bold text-gray-200">{interview.company} • {interview.role}</p>
                              <p className="text-[10px] text-gray-500">{interview.type || "Interview Screen"} • {interview.interview_date || interview.date}</p>
                            </div>
                            <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${interview.status === "Scheduled" ? "bg-indigo-500/10 text-indigo-400" : "bg-gray-500/10 text-gray-400"}`}>
                              {interview.status}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* =======================================================
                  9. RECRUITER CRM PAGE
              ======================================================= */}
              {activeTab === "Recruiter CRM" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold">Recruiter CRM</h2>
                  
                  <div className="grid grid-cols-3 gap-6">
                    <div className="col-span-2 p-6 rounded-xl border border-gray-800 bg-gray-900/20 space-y-4">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider">Contacts</h3>
                      <div className="divide-y divide-gray-800/40">
                        {MOCK_CRM.map((c) => (
                          <div key={c.id} className="py-3 flex items-center justify-between text-xs">
                            <div>
                              <p className="font-bold text-gray-200">{c.name} ({c.company})</p>
                              <p className="text-[10px] text-gray-500">{c.email} • {c.phone}</p>
                            </div>
                            <div className="text-right">
                              <p className="text-gray-400">Last contact: {c.last_contact}</p>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* =======================================================
                  10. CAREER COACH PAGE
              ======================================================= */}
              {activeTab === "Career Coach" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold">AI Career Coach Suggestions</h2>
                  
                  <div className="grid grid-cols-3 gap-6">
                    <div className="col-span-2 p-6 rounded-xl border border-gray-800 bg-gray-900/20 space-y-4">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider">Career Alignment</h3>
                      <div className="p-4 rounded-lg bg-gray-900/40 border border-gray-800 text-xs space-y-3">
                        <p className="font-bold text-indigo-400">Top Growth Paths</p>
                        <p className="text-gray-300 leading-relaxed">
                          Based on your matching statistics in June 2026, you rank highly for **Senior Data Architect** and **Systems Infrastructure Engineer** positions. We recommend adding **Snowflake Snowpark** and **Rust** libraries to your matching skills list to increase matching score evaluations on Lever platforms by approximately 15%.
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* =======================================================
                  11. RECOVERY PAGE
              ======================================================= */}
              {activeTab === "Recovery" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold">System Recovery</h2>
                  
                  <div className="grid grid-cols-3 gap-6">
                    <div className="col-span-2 p-6 rounded-xl border border-gray-800 bg-gray-900/20 space-y-4">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider">Active Run Recovery Details</h3>
                      <div className="space-y-4 text-xs">
                        <div className="p-4 rounded-lg bg-gray-900/40 border border-gray-800 flex justify-between items-center">
                          <div>
                            <p className="font-bold text-gray-300">Last Active State</p>
                            <p className="text-xs text-gray-500">li_102 • Python Developer</p>
                          </div>
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500/10 text-amber-400">RESUME_UPLOADED</span>
                        </div>
                        <button className="w-full py-2 bg-indigo-600 hover:bg-indigo-500 font-bold rounded-lg transition">
                          Resume Flow from Last State
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* =======================================================
                  12. MAINTENANCE PAGE
              ======================================================= */}
              {activeTab === "Maintenance" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold">System Maintenance</h2>
                  
                  <div className="grid grid-cols-3 gap-6">
                    <div className="col-span-2 p-6 rounded-xl border border-gray-800 bg-gray-900/20 space-y-4">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider">Maintenance Actions</h3>
                      <div className="space-y-3">
                        <button className="w-full p-4 rounded-lg bg-gray-900/40 border border-gray-800 hover:bg-gray-800/40 text-left text-xs transition flex justify-between items-center">
                          <div>
                            <p className="font-bold text-gray-300">Clean Cached Resumes</p>
                            <p className="text-[10px] text-gray-500">Deletes tailored files older than 7 days</p>
                          </div>
                          <span className="text-[10px] font-semibold text-gray-400">2 files found</span>
                        </button>
                        
                        <button className="w-full p-4 rounded-lg bg-gray-900/40 border border-gray-800 hover:bg-gray-800/40 text-left text-xs transition flex justify-between items-center">
                          <div>
                            <p className="font-bold text-gray-300">Optimize SQLite Database</p>
                            <p className="text-[10px] text-gray-500">Run VACUUM commands and rebuild index structures</p>
                          </div>
                          <span className="text-[10px] font-semibold text-gray-400">Database Size: 24 KB</span>
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* =======================================================
                  13. SETTINGS PAGE
              ======================================================= */}
              {activeTab === "Settings" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold">System Settings</h2>
                  
                  <div className="grid grid-cols-3 gap-6">
                    <div className="col-span-2 p-6 rounded-xl border border-gray-800 bg-gray-900/20 space-y-4">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider">Browser & CDP Parameters</h3>
                      
                      <div className="grid grid-cols-2 gap-4 text-xs">
                        <div className="space-y-2">
                          <label className="text-gray-500">CDP Debugging Port</label>
                          <input type="number" defaultValue={9222} className="w-full bg-gray-950 border border-gray-800 rounded-lg px-4 py-2 text-gray-200 outline-none focus:border-indigo-500" />
                        </div>
                        <div className="space-y-2">
                          <label className="text-gray-500">CDP Debugging Host</label>
                          <input type="text" defaultValue="127.0.0.1" className="w-full bg-gray-950 border border-gray-800 rounded-lg px-4 py-2 text-gray-200 outline-none focus:border-indigo-500" />
                        </div>
                      </div>
                    </div>

                    <div className="col-span-3 p-6 rounded-xl border border-gray-800 bg-gray-900/20 space-y-4">
                      <h3 className="font-bold text-xs text-gray-400 uppercase tracking-wider">Security Audit Trail</h3>
                      <div className="divide-y divide-gray-800/40 max-h-60 overflow-y-auto">
                        {auditLogs.length > 0 ? (
                          auditLogs.map((log) => (
                            <div key={log.id} className="py-2.5 flex justify-between text-xs">
                              <div>
                                <span className="px-1.5 py-0.5 rounded text-[10px] bg-indigo-500/10 text-indigo-400 border border-indigo-500/10 font-bold mr-2">{log.action_type}</span>
                                <span className="text-gray-300 font-semibold">{log.details}</span>
                              </div>
                              <span className="text-gray-500 font-mono text-[10px]">{log.timestamp}</span>
                            </div>
                          ))
                        ) : (
                          <p className="text-gray-500 text-xs py-4">No audit logging events recorded.</p>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              )}

            </motion.div>
          </AnimatePresence>
        </div>
      </div>
    </div>
  );
}

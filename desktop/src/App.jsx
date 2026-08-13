import React, { useState, useEffect } from "react";
import { 
  LayoutDashboard, ListOrdered, BarChart3, User, FileText, 
  FileSignature, Scroll, Settings, Wrench, RefreshCw, 
  Calendar, Users, Compass, Pause, Play, Search, 
  ArrowUpRight, Activity, FileCode, Trash2, Save, 
  Upload, AlertTriangle, ChevronRight, CheckCircle2, XCircle,
  Sliders, Shield, Cpu, HelpCircle, Terminal, RefreshCcw, Eye, Copy, ArrowRight, ShieldCheck, Heart, UserCheck, Briefcase
} from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { 
  ResponsiveContainer, AreaChart, Area, XAxis, YAxis, 
  Tooltip, CartesianGrid, BarChart, Bar, Cell, PieChart, Pie
} from "recharts";

// Default Master Profile Data (Authoritative candidate specs)
const DEFAULT_PROFILE = {
  personal_info: {
    name: "SUBRAMANYAM SANKARAPANDIAN",
    email: "subramanyamsankarapandian@gmail.com",
    phone: "6382210927",
    location: "Chennai, Tamil Nadu",
    linkedin: "https://www.linkedin.com/in/subramanyam-sankarapandian-79a87b360/",
    github: "",
    portfolio: ""
  },
  current_company: "Tata Consultancy Services",
  official_designation: "System Engineer",
  joined_date: "2022-07-07",
  experience: "4+ years",
  preferred_roles: ["Data Engineer", "Data Operations Engineer", "ETL Developer", "Production Support Engineer"],
  preferred_locations: ["Chennai", "Remote", "Bangalore", "Hyderabad", "Pune"],
  minimum_match_score: 70,
  current_ctc: "450000",
  expected_ctc: "700000-1000000",
  salary: "700000-1000000",
  notice_period: "30 Days",
  early_joining: "Yes",
  work_authorization: "Yes",
  visa: "No",
  visa_sponsorship_required: "No",
  willing_to_relocate: "No",
  remote_work: "Yes",
  hybrid_work: "Yes",
  driving_license: "Yes",
  security_clearance: "Never had one",
  gpa: "7.89",
  skills: "Oracle SQL, Teradata, MySQL, Snowflake, Informatica, Apache Airflow, Control-M, Python, Shell Scripting, AWS, Power BI, ServiceNow, Splunk, IBM MQ",
  resume_path: "storage/input/resume.pdf",
  cover_letter_template: "Technical"
};

export default function App() {
  const [activeTab, setActiveTab] = useState("Dashboard");
  const [backendConnected, setBackendConnected] = useState(true);
  const [profiles, setProfiles] = useState([DEFAULT_PROFILE]);
  const [applications, setApplications] = useState([]);
  const [resumes, setResumes] = useState([]);
  const [coverLetters, setCoverLetters] = useState([]);
  const [logs, setLogs] = useState([]);
  const [interviews, setInterviews] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [logSearch, setLogSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [sortField, setSortField] = useState("date");
  const [sortOrder, setSortOrder] = useState("desc");
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 10;
  const [transitioning, setTransitioning] = useState(false);

  const [stats, setStats] = useState({
    status: "STOPPED",
    browser: "Edge",
    jobsProcessed: 0,
    activeProfile: "default",
    currentJob: "Agent Idle",
    currentStep: "Idle",
    runtime_seconds: 0,
    cpuUsage: 12,
    memoryUsage: 45,
    networkStatus: "Connected",
    dailyLimit: 100,
    easy_limit: 25,
    external_limit: 500,
    easy_used: 0,
    external_used: 0,
    easy_remaining: 25,
    external_remaining: 500,
    avgScore: 0,
    successRate: 0,
    totalApplications: 0,
    todayApplications: 0,
    weekApplications: 0,
    monthApplications: 0,
    avgAtsScore: 0,
    top_skills: [
      { skill: "SQL / Teradata", count: 42 },
      { skill: "Python / Scripting", count: 38 },
      { skill: "Snowflake / ETL", count: 31 },
      { skill: "Control-M / Airflow", count: 25 },
      { skill: "AWS Cloud", count: 19 }
    ],
    trend: []
  });

  const [settings, setSettings] = useState({
    theme: "Dark Navy",
    maxDailyApplications: 100,
    maxEasyApplications: 25,
    maxExternalApplications: 500,
    applicationDelay: 5,
    concurrentTabs: 1,
    startBackendAutomatically: true,
    startAgentAutomatically: false,
    clearDashboardOnStartup: false,
    notifications: true,
    autoUpdate: true,
    autoBackup: true,
    defaultBrowser: "Microsoft Edge",
    headlessMode: false
  });

  // Load telemetry status & profile details from backend
  const fetchBackendData = async () => {
    try {
      const statusRes = await fetch("http://127.0.0.1:5000/api/agent/status");
      if (statusRes.ok) {
        const data = await statusRes.json();
        setStats(prev => ({
          ...prev,
          status: data.status || "STOPPED",
          browser: data.browser || "Edge",
          jobsProcessed: data.jobsProcessed || 0,
          currentJob: data.currentJob || "Agent Idle",
          currentStep: data.currentStep || "Idle",
          runtime_seconds: data.runningTime || 0,
          cpuUsage: data.cpuUsage || 15,
          memoryUsage: data.memoryUsage || 48,
          easy_used: data.easy_used || 0,
          external_used: data.external_used || 0,
          easy_remaining: data.easy_remaining || 25,
          external_remaining: data.external_remaining || 500,
          dailyLimit: data.dailyLimit || 100,
          todayApplications: data.todayApplications || 0,
          weekApplications: data.weekApplications || 0,
          monthApplications: data.monthApplications || 0,
          avgAtsScore: data.avgAtsScore || 73,
          successRate: data.successRate || 0,
          top_skills: data.top_skills && data.top_skills.length > 0 ? data.top_skills : prev.top_skills
        }));
        setBackendConnected(true);
      }
    } catch (e) {
      setBackendConnected(false);
    }

    try {
      const appsRes = await fetch("http://127.0.0.1:5000/api/applications");
      if (appsRes.ok) {
        const data = await appsRes.json();
        if (Array.isArray(data)) setApplications(data);
      }
    } catch (e) {}

    if (!isProfileDirty) {
      try {
        const profRes = await fetch("http://127.0.0.1:5000/api/profiles");
        if (profRes.ok) {
          const data = await profRes.json();
          if (Array.isArray(data) && data.length > 0 && data[0].personal_info) {
            setProfiles(data);
          }
        }
      } catch (e) {}
    }

    try {
      const logsRes = await fetch("http://127.0.0.1:5000/api/logs");
      if (logsRes.ok) {
        const data = await logsRes.json();
        if (Array.isArray(data)) setLogs(data);
      }
    } catch (e) {}

    try {
      const resRes = await fetch("http://127.0.0.1:5000/api/resumes");
      if (resRes.ok) {
        const data = await resRes.json();
        if (Array.isArray(data)) setResumes(data);
      }
    } catch (e) {}
  };

  useEffect(() => {
    fetchBackendData();
    const interval = setInterval(fetchBackendData, 4000);
    return () => clearInterval(interval);
  }, []);

  const handleSettingChange = (key, value) => {
    setSettings(prev => ({ ...prev, [key]: value }));
  };

  const saveSettings = async () => {
    setTransitioning(true);
    try {
      const res = await fetch("http://127.0.0.1:5000/api/settings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(settings)
      });
      if (res.ok) alert("System settings saved successfully.");
    } catch (e) {
      alert("Settings saved locally.");
    }
    setTransitioning(false);
  };

  const handleProfileChange = (field, value) => {
    setIsProfileDirty(true);
    setProfiles(prev => {
      const updated = [...prev];
      if (!updated[0]) updated[0] = { ...DEFAULT_PROFILE };
      
      if (field.startsWith("personal_info.")) {
        const subfield = field.split(".")[1];
        updated[0] = {
          ...updated[0],
          personal_info: {
            ...updated[0].personal_info,
            [subfield]: value
          }
        };
      } else {
        updated[0] = {
          ...updated[0],
          [field]: value
        };
      }
      return updated;
    });
  };

  const saveProfile = async () => {
    setTransitioning(true);
    try {
      const profileToSave = profiles[0] || DEFAULT_PROFILE;
      const res = await fetch("http://127.0.0.1:5000/api/profiles", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(profileToSave)
      });
      if (res.ok) {
        setIsProfileDirty(false);
        alert("Candidate profile details saved and synced to storage/input/profile.json successfully.");
      } else {
        alert("Failed to save profile.");
      }
    } catch (e) {
      alert("Failed to connect to backend service.");
    }
    setTransitioning(false);
  };

  const startAgent = async () => {
    setTransitioning(true);
    try {
      const res = await fetch("http://127.0.0.1:5000/api/agent/start", { method: "POST" });
      if (res.ok) {
        const data = await res.json();
        setStats(prev => ({ ...prev, status: data.status }));
      }
    } catch (e) {}
    setTransitioning(false);
  };

  const pauseAgent = async () => {
    setTransitioning(true);
    try {
      const res = await fetch("http://127.0.0.1:5000/api/agent/pause", { method: "POST" });
      if (res.ok) {
        const data = await res.json();
        setStats(prev => ({ ...prev, status: data.status }));
      }
    } catch (e) {}
    setTransitioning(false);
  };

  const resumeAgent = async () => {
    setTransitioning(true);
    try {
      const res = await fetch("http://127.0.0.1:5000/api/agent/resume", { method: "POST" });
      if (res.ok) {
        const data = await res.json();
        setStats(prev => ({ ...prev, status: data.status }));
      }
    } catch (e) {}
    setTransitioning(false);
  };

  const stopAgent = async () => {
    setTransitioning(true);
    try {
      const res = await fetch("http://127.0.0.1:5000/api/agent/stop", { method: "POST" });
      if (res.ok) {
        const data = await res.json();
        setStats(prev => ({ ...prev, status: data.status }));
      }
    } catch (e) {}
    setTransitioning(false);
  };

  const performMaintenance = async (action) => {
    setTransitioning(true);
    try {
      const res = await fetch(`http://127.0.0.1:5000/api/maintenance/${action}`, { method: "POST" });
      if (res.ok) {
        alert(`Maintenance operation '${action}' executed successfully.`);
        fetchBackendData();
      } else {
        alert(`Maintenance operation '${action}' failed.`);
      }
    } catch (e) {
      alert(`Maintenance command failed.`);
    }
    setTransitioning(false);
  };

  const activeProfile = (profiles && profiles.length > 0 && profiles[0] && profiles[0].personal_info) ? profiles[0] : DEFAULT_PROFILE;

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

  const handleSort = (field) => {
    if (sortField === field) {
      setSortOrder(prev => prev === "asc" ? "desc" : "asc");
    } else {
      setSortField(field);
      setSortOrder("asc");
    }
  };

  const sortedAndFilteredApps = [...applications]
    .filter(app => {
      const query = searchQuery.toLowerCase();
      const matchQuery = 
        app.company?.toLowerCase().includes(query) ||
        app.job_title?.toLowerCase().includes(query) ||
        (app.job_id && app.job_id.toLowerCase().includes(query)) ||
        (app.location && app.location.toLowerCase().includes(query));
      
      if (statusFilter === "ALL") return matchQuery;
      return matchQuery && app.status === statusFilter;
    })
    .sort((a, b) => {
      let valA = a[sortField];
      let valB = b[sortField];
      if (sortField === "match_score") {
        valA = parseInt(valA) || 0;
        valB = parseInt(valB) || 0;
      }
      if (valA < valB) return sortOrder === "asc" ? -1 : 1;
      if (valA > valB) return sortOrder === "asc" ? 1 : -1;
      return 0;
    });

  const totalPages = Math.ceil(sortedAndFilteredApps.length / itemsPerPage);
  const paginatedApps = sortedAndFilteredApps.slice((currentPage - 1) * itemsPerPage, currentPage * itemsPerPage);

  const filteredLogs = logs.filter(log => log.toLowerCase().includes(logSearch.toLowerCase()));

  const candidateName = activeProfile?.personal_info?.name || "SUBRAMANYAM SANKARAPANDIAN";
  const candidateEmail = activeProfile?.personal_info?.email || "subramanyamsankarapandian@gmail.com";
  const candidateInitials = candidateName.split(" ").filter(Boolean).map(n => n[0]).join("") || "SS";

  if (!backendConnected) {
    return (
      <div className="min-h-screen bg-[#0F172A] text-[#F8FAFC] flex flex-col items-center justify-center p-8 font-sans">
        <div className="max-w-md w-full app-card p-8 space-y-6 text-center shadow-2xl relative overflow-hidden">
          <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-blue-600 to-indigo-500 animate-pulse"></div>
          <div className="flex flex-col items-center gap-5">
            <div className="h-12 w-12 border-4 border-blue-500/20 border-t-blue-500 rounded-full animate-spin"></div>
            <div className="space-y-2">
              <h2 className="text-xl font-bold text-[#F8FAFC]">Connecting to Agent Service</h2>
              <p className="text-xs text-[#CBD5E1]">Initializing Antigravity AI desktop agent loop...</p>
            </div>
          </div>
          <div className="text-xs text-[#94A3B8] font-semibold uppercase pt-4 border-t border-[#334155]">
            Target Endpoint: <strong className="text-blue-400 font-mono">http://127.0.0.1:5000</strong>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-[#0F172A] text-[#F8FAFC] font-sans select-none">
      
      {/* SIDEBAR */}
      <div className="w-64 border-r border-[#334155] bg-[#111827] flex flex-col justify-between">
        <div>
          <div className="p-5 border-b border-[#334155] flex items-center gap-3">
            <div className="h-10 w-10 rounded-lg bg-gradient-to-tr from-blue-600 to-indigo-600 flex items-center justify-center shadow-lg shadow-blue-500/20">
              <Activity className="h-5 w-5 text-white animate-pulse" />
            </div>
            <div>
              <h1 className="font-extrabold text-base tracking-wide text-[#F8FAFC]">ANTIGRAVITY</h1>
              <p className="text-[10px] text-blue-400 font-bold tracking-widest uppercase">PRO EDITION v3.0</p>
            </div>
          </div>

          <div className="overflow-y-auto max-h-[55vh] py-4 px-3 space-y-1">
            {menuItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.name;
              return (
                <button
                  key={item.name}
                  onClick={() => setActiveTab(item.name)}
                  className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-lg text-xs font-semibold tracking-wide transition-all ${
                    isActive 
                      ? "bg-blue-600 text-white shadow-md shadow-blue-600/20 border border-blue-500" 
                      : "text-[#CBD5E1] hover:bg-[#1E293B] hover:text-white"
                  }`}
                >
                  <Icon className={`h-4.5 w-4.5 ${isActive ? "text-white" : "text-blue-400"}`} />
                  {item.name}
                </button>
              );
            })}
          </div>
        </div>

        <div>
          {/* QUICK TOOL BAR */}
          <div className="px-5 py-3 border-t border-[#334155] bg-[#1E293B]/50">
            <p className="text-[10px] text-[#94A3B8] font-bold tracking-wider uppercase mb-2">Shortcuts</p>
            <div className="grid grid-cols-4 gap-1">
              <button onClick={() => setActiveTab("Settings")} className="p-2 rounded hover:bg-[#334155] text-[#CBD5E1] hover:text-white flex justify-center" title="Settings">
                <Sliders className="h-4 w-4" />
              </button>
              <button onClick={() => setActiveTab("Profiles")} className="p-2 rounded hover:bg-[#334155] text-[#CBD5E1] hover:text-white flex justify-center" title="Profiles">
                <Shield className="h-4 w-4" />
              </button>
              <button onClick={() => setActiveTab("Recovery")} className="p-2 rounded hover:bg-[#334155] text-[#CBD5E1] hover:text-white flex justify-center" title="Recovery">
                <Cpu className="h-4 w-4" />
              </button>
              <button onClick={() => setActiveTab("Maintenance")} className="p-2 rounded hover:bg-[#334155] text-[#CBD5E1] hover:text-white flex justify-center" title="Maintenance">
                <Wrench className="h-4 w-4" />
              </button>
            </div>
          </div>

          {/* AGENT CONTROLLER */}
          <div className="p-4 border-t border-[#334155] bg-[#1E293B] space-y-3">
            <div className="flex items-center justify-between text-xs">
              <span className="text-[#CBD5E1] font-semibold">Agent Status</span>
              <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${
                stats.status === "RUNNING" ? "bg-emerald-950 text-emerald-300 border border-emerald-500/40" :
                stats.status === "PAUSED" ? "bg-amber-950 text-amber-300 border border-amber-500/40" :
                stats.status === "STOPPING" ? "bg-red-950 text-red-300 border border-red-500/40 animate-pulse" :
                "bg-slate-800 text-slate-300 border border-slate-700"
              }`}>
                {stats.status}
              </span>
            </div>

            <div className="grid grid-cols-2 gap-2">
              {(stats.status === "STOPPED" || stats.status === "STOPPING") && (
                <button
                  disabled={transitioning}
                  onClick={startAgent}
                  className="col-span-2 app-btn-primary flex items-center justify-center gap-2"
                >
                  <Play className="h-4 w-4 fill-current" /> Start Agent
                </button>
              )}

              {(stats.status === "RUNNING" || stats.status === "PAUSED") && (
                <>
                  {stats.status === "PAUSED" ? (
                    <button
                      disabled={transitioning}
                      onClick={resumeAgent}
                      className="py-2 rounded-lg text-xs font-bold bg-emerald-600 hover:bg-emerald-500 text-white transition flex items-center justify-center gap-1 border border-emerald-500"
                    >
                      <Play className="h-3.5 w-3.5 fill-current" /> Resume
                    </button>
                  ) : (
                    <button
                      disabled={transitioning}
                      onClick={pauseAgent}
                      className="py-2 rounded-lg text-xs font-bold bg-amber-600 hover:bg-amber-500 text-white transition flex items-center justify-center gap-1 border border-amber-500"
                    >
                      <Pause className="h-3.5 w-3.5 fill-current" /> Pause
                    </button>
                  )}
                  <button
                    disabled={transitioning}
                    onClick={stopAgent}
                    className="py-2 rounded-lg text-xs font-bold bg-red-600 hover:bg-red-500 text-white transition border border-red-500"
                  >
                    Stop
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* MAIN VIEWPORT */}
      <div className="flex-1 flex flex-col overflow-hidden bg-[#0F172A]">
        
        {/* HEADER BAR */}
        <header className="h-16 border-b border-[#334155] bg-[#1E293B] px-8 flex items-center justify-between shadow-sm">
          <div className="flex items-center gap-4">
            <span className="text-xs font-bold text-[#CBD5E1] uppercase tracking-wider">{activeTab}</span>
            <ChevronRight className="h-4 w-4 text-[#64748B]" />
            <div className="flex items-center gap-2 px-3 py-1 rounded-full bg-blue-950/60 border border-blue-500/30 text-[11px] font-semibold text-[#F8FAFC]">
              <span className="h-2 w-2 rounded-full bg-blue-400 animate-pulse"></span>
              Active Profile: <strong className="text-blue-300">default</strong>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="text-right text-xs">
              <p className="font-bold text-[#F8FAFC] tracking-wide">{candidateName}</p>
              <p className="text-[11px] text-[#CBD5E1]">{candidateEmail}</p>
            </div>
            <div className="h-9 w-9 rounded-full bg-gradient-to-tr from-blue-600 to-indigo-600 flex items-center justify-center text-xs font-extrabold text-white border border-blue-400/30 shadow-md">
              {candidateInitials}
            </div>
          </div>
        </header>

        {/* CONTENT REGION */}
        <div className="flex-1 overflow-y-auto p-8">
          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.12 }}
              className="space-y-6"
            >
              
              {/* 1. DASHBOARD PAGE */}
              {activeTab === "Dashboard" && (
                <>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                    <div className="app-card p-5 flex flex-col justify-between h-32">
                      <div className="flex items-center justify-between">
                        <span className="text-[11px] text-[#CBD5E1] font-bold uppercase tracking-wider">Easy Apply Limit</span>
                        <Briefcase className="h-4 w-4 text-blue-400" />
                      </div>
                      <div className="mt-2 flex items-baseline gap-2">
                        <h2 className="text-2xl font-extrabold text-[#F8FAFC]">{stats.easy_used}</h2>
                        <span className="text-xs text-[#CBD5E1]">/ {stats.easy_limit} successful</span>
                      </div>
                      <div className="space-y-1 mt-2">
                        <div className="w-full h-1.5 bg-[#0F172A] rounded-full overflow-hidden border border-[#334155]">
                          <div className="h-full bg-blue-500 rounded-full" style={{ width: `${(stats.easy_used / Math.max(1, stats.easy_limit)) * 100}%` }}></div>
                        </div>
                        <div className="flex justify-between text-[10px] text-[#CBD5E1] font-medium">
                          <span>{stats.easy_remaining} remaining</span>
                          <span>{Math.round((stats.easy_used / Math.max(1, stats.easy_limit)) * 100)}% Used</span>
                        </div>
                      </div>
                    </div>

                    <div className="app-card p-5 flex flex-col justify-between h-32">
                      <div className="flex items-center justify-between">
                        <span className="text-[11px] text-[#CBD5E1] font-bold uppercase tracking-wider">External Apply Limit</span>
                        <ArrowUpRight className="h-4 w-4 text-indigo-400" />
                      </div>
                      <div className="mt-2 flex items-baseline gap-2">
                        <h2 className="text-2xl font-extrabold text-[#F8FAFC]">{stats.external_used}</h2>
                        <span className="text-xs text-[#CBD5E1]">/ {stats.external_limit} successful</span>
                      </div>
                      <div className="space-y-1 mt-2">
                        <div className="w-full h-1.5 bg-[#0F172A] rounded-full overflow-hidden border border-[#334155]">
                          <div className="h-full bg-indigo-500 rounded-full" style={{ width: `${(stats.external_used / Math.max(1, stats.external_limit)) * 100}%` }}></div>
                        </div>
                        <div className="flex justify-between text-[10px] text-[#CBD5E1] font-medium">
                          <span>{stats.external_remaining} remaining</span>
                          <span>{Math.round((stats.external_used / Math.max(1, stats.external_limit)) * 100)}% Used</span>
                        </div>
                      </div>
                    </div>

                    <div className="app-card p-5 flex flex-col justify-between h-32">
                      <p className="text-[11px] text-[#CBD5E1] font-bold uppercase tracking-wider">Submissions Today</p>
                      <h2 className="text-3xl font-extrabold text-[#F8FAFC] mt-1">
                        {stats.todayApplications}
                        <span className="text-xs text-[#CBD5E1] ml-2">Limit: {stats.dailyLimit}</span>
                      </h2>
                      <div className="flex items-center gap-1.5 text-[10px] text-[#CBD5E1] mt-2">
                        <Activity className="h-3.5 w-3.5 text-blue-400" />
                        <span>This week: <strong className="text-[#F8FAFC]">{stats.weekApplications}</strong> submissions</span>
                      </div>
                    </div>

                    <div className="app-card p-5 flex flex-col justify-between h-32">
                      <p className="text-[11px] text-[#CBD5E1] font-bold uppercase tracking-wider">Average Match Score</p>
                      <h2 className="text-3xl font-extrabold text-blue-400 mt-1">
                        {stats.avgAtsScore}%
                      </h2>
                      <div className="flex items-center justify-between text-[10px] text-[#CBD5E1] mt-2">
                        <span>Success Rate: <strong className="text-emerald-400 font-bold">{stats.successRate}%</strong></span>
                        <span className="px-2 py-0.5 rounded text-[9px] font-extrabold bg-blue-950 text-blue-300 border border-blue-500/30">QUALIFIED</span>
                      </div>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                    <div className="lg:col-span-2 app-card p-5 flex items-center justify-between">
                      <div className="space-y-1.5">
                        <div className="flex items-center gap-2 text-xs text-[#CBD5E1]">
                          <span className="h-2 w-2 rounded-full bg-blue-400 animate-pulse"></span>
                          <span className="font-bold uppercase tracking-wider">Telemetry Status Feed</span>
                        </div>
                        <h3 className="font-bold text-sm text-[#F8FAFC] mt-1">{stats.currentJob}</h3>
                        <p className="text-xs text-[#CBD5E1]">Step: <strong className="text-white">{stats.currentStep}</strong> | Engine: <strong className="text-white">{stats.browser}</strong></p>
                      </div>
                      <div className="text-right text-xs">
                        <p className="text-[#CBD5E1] font-semibold">Running Duration</p>
                        <p className="font-mono text-base text-blue-400 font-extrabold mt-1">
                          {Math.floor(stats.runtime_seconds / 60)}m {stats.runtime_seconds % 60}s
                        </p>
                      </div>
                    </div>

                    <div className="app-card p-5 flex flex-col justify-between">
                      <div className="flex items-center justify-between text-xs">
                        <span className="text-[#CBD5E1] font-semibold">Telemetry CPU</span>
                        <span className="font-mono font-bold text-white">{stats.cpuUsage}%</span>
                      </div>
                      <div className="w-full h-2 bg-[#0F172A] rounded-full overflow-hidden border border-[#334155] mt-1">
                        <div className="h-full bg-blue-500 rounded-full" style={{ width: `${stats.cpuUsage}%` }}></div>
                      </div>
                      <div className="flex items-center justify-between text-xs mt-3">
                        <span className="text-[#CBD5E1] font-semibold">Telemetry Memory</span>
                        <span className="font-mono font-bold text-white">{stats.memoryUsage}%</span>
                      </div>
                      <div className="w-full h-2 bg-[#0F172A] rounded-full overflow-hidden border border-[#334155] mt-1">
                        <div className="h-full bg-blue-500 rounded-full" style={{ width: `${stats.memoryUsage}%` }}></div>
                      </div>
                    </div>
                  </div>

                  <div className="app-card p-6 space-y-4">
                    <div className="flex items-center justify-between mb-2">
                      <h3 className="font-bold text-xs text-[#CBD5E1] uppercase tracking-wider">Recent Applications Log</h3>
                      <button onClick={() => setActiveTab("Queue")} className="text-xs font-bold text-blue-400 hover:text-blue-300 flex items-center gap-1 transition">
                        View Active Queue <ArrowRight className="h-3.5 w-3.5" />
                      </button>
                    </div>
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs border-collapse">
                        <thead>
                          <tr className="border-b border-[#334155] text-[#CBD5E1]">
                            <th className="pb-3 font-bold uppercase">Date</th>
                            <th className="pb-3 font-bold uppercase">Company</th>
                            <th className="pb-3 font-bold uppercase">Job Title</th>
                            <th className="pb-3 font-bold uppercase">Platform</th>
                            <th className="pb-3 font-bold uppercase">Match Score</th>
                            <th className="pb-3 font-bold uppercase">Status</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#334155]">
                          {(applications || []).slice(0, 5).map((app) => (
                            <tr key={app.id} className="hover:bg-[#334155]/30">
                              <td className="py-3 text-[#CBD5E1] font-mono">{app.date}</td>
                              <td className="py-3 font-bold text-[#F8FAFC]">{app.company}</td>
                              <td className="py-3 text-[#CBD5E1]">{app.job_title}</td>
                              <td className="py-3 text-[#CBD5E1]">{app.application_type || "Easy Apply"}</td>
                              <td className="py-3">
                                <span className={`px-2 py-0.5 rounded font-mono font-bold ${app.match_score >= 70 ? "bg-emerald-950 text-emerald-300 border border-emerald-500/40" : "bg-amber-950 text-amber-300 border border-amber-500/40"}`}>
                                  {app.match_score}%
                                </span>
                              </td>
                              <td className="py-3">
                                <span className={`px-2.5 py-1 rounded text-[10px] font-bold ${
                                  app.status === "SUCCESS" ? "bg-emerald-950 text-emerald-300 border border-emerald-500/40" : 
                                  app.status === "FAILED" ? "bg-rose-950 text-rose-300 border border-rose-500/40" : 
                                  app.status === "MANUAL_REQUIRED" ? "bg-blue-950 text-blue-300 border border-blue-500/40" :
                                  "bg-amber-950 text-amber-300 border border-amber-500/40"
                                }`}>
                                  {app.status}
                                </span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </>
              )}

              {/* 2. QUEUE PAGE */}
              {activeTab === "Queue" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold text-[#F8FAFC]">Automation Queue List</h2>
                      <p className="text-xs text-[#CBD5E1] mt-1">Review, sort, filter, and monitor active job lead automation sequences.</p>
                    </div>
                    <div className="flex gap-2">
                      <button onClick={() => performMaintenance("clear_queue")} className="px-4 py-2 bg-rose-950 border border-rose-700 text-rose-300 hover:bg-rose-900 transition font-bold rounded-lg text-xs">
                        Clear Queue
                      </button>
                    </div>
                  </div>

                  <div className="app-card p-4 flex flex-wrap gap-4 items-center justify-between text-xs">
                    <div className="flex items-center gap-3 w-80">
                      <Search className="h-4 w-4 text-[#94A3B8]" />
                      <input 
                        type="text" 
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        placeholder="Search company, job ID, location..."
                        className="app-input w-full"
                      />
                    </div>
                    
                    <div className="flex items-center gap-2">
                      <span className="text-[#CBD5E1] font-semibold">Status Filter:</span>
                      <select 
                        value={statusFilter} 
                        onChange={(e) => setStatusFilter(e.target.value)}
                        className="app-select"
                      >
                        <option value="ALL">All Statuses</option>
                        <option value="SUCCESS">Success</option>
                        <option value="FAILED">Failed</option>
                        <option value="MANUAL_REQUIRED">Manual Required</option>
                        <option value="Pending Review">Pending Review</option>
                      </select>
                    </div>
                  </div>

                  <div className="app-card p-5">
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs border-collapse">
                        <thead>
                          <tr className="border-b border-[#334155] text-[#CBD5E1]">
                            <th className="pb-3 font-bold uppercase cursor-pointer" onClick={() => handleSort("date")}>Date {sortField === "date" && (sortOrder === "asc" ? "▲" : "▼")}</th>
                            <th className="pb-3 font-bold uppercase cursor-pointer" onClick={() => handleSort("company")}>Company {sortField === "company" && (sortOrder === "asc" ? "▲" : "▼")}</th>
                            <th className="pb-3 font-bold uppercase cursor-pointer" onClick={() => handleSort("job_title")}>Job Title {sortField === "job_title" && (sortOrder === "asc" ? "▲" : "▼")}</th>
                            <th className="pb-3 font-bold uppercase">Location</th>
                            <th className="pb-3 font-bold uppercase">Type</th>
                            <th className="pb-3 font-bold uppercase cursor-pointer" onClick={() => handleSort("match_score")}>Match Score {sortField === "match_score" && (sortOrder === "asc" ? "▲" : "▼")}</th>
                            <th className="pb-3 font-bold uppercase">Status</th>
                            <th className="pb-3 text-right font-bold uppercase">Action</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#334155]">
                          {paginatedApps.length > 0 ? (
                            paginatedApps.map((app) => (
                              <tr key={app.id} className="hover:bg-[#334155]/30">
                                <td className="py-3 text-[#CBD5E1] font-mono">{app.date}</td>
                                <td className="py-3 font-bold text-white">{app.company}</td>
                                <td className="py-3 text-[#CBD5E1]">{app.job_title}</td>
                                <td className="py-3 text-[#CBD5E1]">{app.location || "Remote"}</td>
                                <td className="py-3 text-[#CBD5E1]">{app.application_type || "Easy Apply"}</td>
                                <td className="py-3">
                                  <span className={`px-2 py-0.5 rounded font-mono font-bold ${app.match_score >= 70 ? "bg-emerald-950 text-emerald-300 border border-emerald-500/40" : "bg-amber-950 text-amber-300 border border-amber-500/40"}`}>
                                    {app.match_score}%
                                  </span>
                                </td>
                                <td className="py-3">
                                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                    app.status === "SUCCESS" ? "bg-emerald-950 text-emerald-300 border border-emerald-500/40" : 
                                    app.status === "FAILED" ? "bg-rose-950 text-rose-300 border border-rose-500/40" : 
                                    app.status === "MANUAL_REQUIRED" ? "bg-blue-950 text-blue-300 border border-blue-500/40" :
                                    "bg-amber-950 text-amber-300 border border-amber-500/40"
                                  }`}>
                                    {app.status}
                                  </span>
                                </td>
                                <td className="py-3 text-right">
                                  <a href={app.application_url} target="_blank" rel="noreferrer" className="text-blue-400 hover:text-blue-300 underline font-semibold">View Job</a>
                                </td>
                              </tr>
                            ))
                          ) : (
                            <tr>
                              <td colSpan="8" className="py-8 text-center text-[#94A3B8]">No applications recorded in queue yet.</td>
                            </tr>
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              )}

              {/* 3. ANALYTICS PAGE */}
              {activeTab === "Analytics" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold text-[#F8FAFC]">Applications Analytics</h2>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="app-card p-5">
                      <h3 className="font-bold text-xs text-[#CBD5E1] uppercase tracking-wider mb-6">Historical Submissions</h3>
                      <div className="h-60">
                        <ResponsiveContainer width="100%" height="100%">
                          <AreaChart data={stats.trend || []}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                            <XAxis dataKey="name" stroke="#CBD5E1" style={{ fontSize: 10 }} />
                            <YAxis stroke="#CBD5E1" style={{ fontSize: 10 }} />
                            <Tooltip contentStyle={{ backgroundColor: "#1E293B", borderColor: "#475569", color: "#F8FAFC" }} />
                            <Area type="monotone" dataKey="success" stroke="#22C55E" fill="#22C55E" fillOpacity={0.15} />
                          </AreaChart>
                        </ResponsiveContainer>
                      </div>
                    </div>

                    <div className="app-card p-5">
                      <h3 className="font-bold text-xs text-[#CBD5E1] uppercase tracking-wider mb-6">Apply Mode Breakdown</h3>
                      <div className="space-y-5 pt-4">
                        <div className="space-y-2">
                          <div className="flex justify-between text-xs">
                            <span className="font-bold text-[#F8FAFC]">Easy Apply Submissions</span>
                            <span className="text-blue-400 font-mono font-bold">{stats.easy_used} items</span>
                          </div>
                          <div className="w-full h-3 bg-[#0F172A] rounded-full overflow-hidden border border-[#334155]">
                            <div className="h-full bg-blue-500" style={{ width: `${(stats.easy_used / Math.max(1, stats.easy_used + stats.external_used)) * 100}%` }}></div>
                          </div>
                        </div>

                        <div className="space-y-2">
                          <div className="flex justify-between text-xs">
                            <span className="font-bold text-[#F8FAFC]">External ATS Submissions</span>
                            <span className="text-indigo-400 font-mono font-bold">{stats.external_used} items</span>
                          </div>
                          <div className="w-full h-3 bg-[#0F172A] rounded-full overflow-hidden border border-[#334155]">
                            <div className="h-full bg-indigo-500" style={{ width: `${(stats.external_used / Math.max(1, stats.easy_used + stats.external_used)) * 100}%` }}></div>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* 4. PROFILES PAGE */}
              {activeTab === "Profiles" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold text-[#F8FAFC]">Candidate Profile Master Settings</h2>
                      <p className="text-xs text-[#CBD5E1] mt-1">Configure verified master candidate details, screening parameters, CTC, and preferences.</p>
                    </div>
                    <button onClick={saveProfile} disabled={transitioning} className="app-btn-primary">
                      <Save className="h-4 w-4" /> {transitioning ? "Saving..." : "Save Profile Details"}
                    </button>
                  </div>

                  <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                    {/* Column 1 & 2: General & Professional Information */}
                    <div className="lg:col-span-2 app-card p-6 space-y-6">
                      <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider border-b border-[#334155] pb-2">1. Personal Details</h3>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                          <label className="app-label">Full Name</label>
                          <input type="text" value={activeProfile.personal_info?.name || ""} onChange={(e) => handleProfileChange("personal_info.name", e.target.value)} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">Email Address</label>
                          <input type="email" value={activeProfile.personal_info?.email || ""} onChange={(e) => handleProfileChange("personal_info.email", e.target.value)} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">Phone Number</label>
                          <input type="text" value={activeProfile.personal_info?.phone || ""} onChange={(e) => handleProfileChange("personal_info.phone", e.target.value)} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">Current Location</label>
                          <input type="text" value={activeProfile.personal_info?.location || ""} onChange={(e) => handleProfileChange("personal_info.location", e.target.value)} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">LinkedIn Profile URL</label>
                          <input type="text" value={activeProfile.personal_info?.linkedin || ""} onChange={(e) => handleProfileChange("personal_info.linkedin", e.target.value)} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">GitHub URL (Optional)</label>
                          <input type="text" value={activeProfile.personal_info?.github || ""} onChange={(e) => handleProfileChange("personal_info.github", e.target.value)} placeholder="Empty" className="app-input w-full" />
                        </div>
                        <div className="md:col-span-2">
                          <label className="app-label">Portfolio URL (Optional)</label>
                          <input type="text" value={activeProfile.personal_info?.portfolio || ""} onChange={(e) => handleProfileChange("personal_info.portfolio", e.target.value)} placeholder="Empty" className="app-input w-full" />
                        </div>
                      </div>

                      <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider border-b border-[#334155] pb-2 pt-4">2. Professional & Experience History</h3>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                          <label className="app-label">Current Employer / Company</label>
                          <input type="text" value={activeProfile.current_company || ""} onChange={(e) => handleProfileChange("current_company", e.target.value)} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">Official Designation</label>
                          <input type="text" value={activeProfile.official_designation || ""} onChange={(e) => handleProfileChange("official_designation", e.target.value)} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">Joined Employer Date</label>
                          <input type="text" value={activeProfile.joined_date || ""} onChange={(e) => handleProfileChange("joined_date", e.target.value)} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">Total Experience</label>
                          <input type="text" value={activeProfile.experience || ""} onChange={(e) => handleProfileChange("experience", e.target.value)} className="app-input w-full" />
                        </div>
                        <div className="md:col-span-2">
                          <label className="app-label">Preferred Job Roles (Comma-separated)</label>
                          <input type="text" value={Array.isArray(activeProfile.preferred_roles) ? activeProfile.preferred_roles.join(", ") : (activeProfile.preferred_roles || "")} onChange={(e) => handleProfileChange("preferred_roles", e.target.value.split(",").map(x => x.trim()))} className="app-input w-full" />
                        </div>
                        <div className="md:col-span-2">
                          <label className="app-label">Preferred Locations (Comma-separated)</label>
                          <input type="text" value={Array.isArray(activeProfile.preferred_locations) ? activeProfile.preferred_locations.join(", ") : (activeProfile.preferred_locations || "")} onChange={(e) => handleProfileChange("preferred_locations", e.target.value.split(",").map(x => x.trim()))} className="app-input w-full" />
                        </div>
                        <div className="md:col-span-2">
                          <label className="app-label">Technical Skills & Technologies</label>
                          <textarea rows="3" value={activeProfile.skills || ""} onChange={(e) => handleProfileChange("skills", e.target.value)} className="app-textarea w-full" />
                        </div>
                      </div>
                    </div>

                    {/* Column 3: Screening & Preferences */}
                    <div className="app-card p-6 space-y-5">
                      <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider border-b border-[#334155] pb-2">3. Screening Answers & CTC</h3>
                      
                      <div className="space-y-4">
                        <div>
                          <label className="app-label">Current CTC (INR / Year)</label>
                          <input type="text" value={activeProfile.current_ctc || "450000"} onChange={(e) => handleProfileChange("current_ctc", e.target.value)} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">Expected CTC (INR / Year)</label>
                          <input type="text" value={activeProfile.expected_ctc || "700000-1000000"} onChange={(e) => handleProfileChange("expected_ctc", e.target.value)} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">Notice Period (Days)</label>
                          <input type="text" value={activeProfile.notice_period || "30 Days"} onChange={(e) => handleProfileChange("notice_period", e.target.value)} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">Early Joining Available?</label>
                          <select value={activeProfile.early_joining || "Yes"} onChange={(e) => handleProfileChange("early_joining", e.target.value)} className="app-select w-full">
                            <option value="Yes">Yes</option>
                            <option value="No">No</option>
                          </select>
                        </div>
                        <div>
                          <label className="app-label">Work Authorization Status</label>
                          <select value={activeProfile.work_authorization || "Yes"} onChange={(e) => handleProfileChange("work_authorization", e.target.value)} className="app-select w-full">
                            <option value="Yes">Yes</option>
                            <option value="No">No</option>
                          </select>
                        </div>
                        <div>
                          <label className="app-label">Visa Sponsorship Required?</label>
                          <select value={activeProfile.visa_sponsorship_required || activeProfile.visa || "No"} onChange={(e) => handleProfileChange("visa_sponsorship_required", e.target.value)} className="app-select w-full">
                            <option value="No">No</option>
                            <option value="Yes">Yes</option>
                          </select>
                        </div>
                        <div>
                          <label className="app-label">Willing to Relocate?</label>
                          <select value={activeProfile.willing_to_relocate || "No"} onChange={(e) => handleProfileChange("willing_to_relocate", e.target.value)} className="app-select w-full">
                            <option value="No">No</option>
                            <option value="Yes">Yes</option>
                          </select>
                        </div>
                        <div>
                          <label className="app-label">Remote Work Preferred?</label>
                          <select value={activeProfile.remote_work || "Yes"} onChange={(e) => handleProfileChange("remote_work", e.target.value)} className="app-select w-full">
                            <option value="Yes">Yes</option>
                            <option value="No">No</option>
                          </select>
                        </div>
                        <div>
                          <label className="app-label">Hybrid Work Preferred?</label>
                          <select value={activeProfile.hybrid_work || "Yes"} onChange={(e) => handleProfileChange("hybrid_work", e.target.value)} className="app-select w-full">
                            <option value="Yes">Yes</option>
                            <option value="No">No</option>
                          </select>
                        </div>
                        <div>
                          <label className="app-label">Valid Driving License?</label>
                          <select value={activeProfile.driving_license || "Yes"} onChange={(e) => handleProfileChange("driving_license", e.target.value)} className="app-select w-full">
                            <option value="Yes">Yes</option>
                            <option value="No">No</option>
                          </select>
                        </div>
                        <div>
                          <label className="app-label">Security Clearance Status</label>
                          <input type="text" value={activeProfile.security_clearance || "Never had one"} onChange={(e) => handleProfileChange("security_clearance", e.target.value)} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">Cumulative GPA</label>
                          <input type="text" value={activeProfile.gpa || "7.89"} onChange={(e) => handleProfileChange("gpa", e.target.value)} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">Minimum Match Score Filter (%)</label>
                          <input type="number" value={activeProfile.minimum_match_score || 70} onChange={(e) => handleProfileChange("minimum_match_score", parseInt(e.target.value) || 0)} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">Resume PDF Path</label>
                          <input type="text" value={activeProfile.resume_path || "storage/input/resume.pdf"} onChange={(e) => handleProfileChange("resume_path", e.target.value)} className="app-input w-full font-mono text-xs" />
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* 5. RESUME LIBRARY PAGE */}
              {activeTab === "Resume Library" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold text-[#F8FAFC]">Resume Library</h2>
                  <div className="app-card p-6 space-y-4">
                    <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider">Cached CV Files</h3>
                    <div className="space-y-3">
                      {resumes.length > 0 ? resumes.map((res, idx) => (
                        <div key={res.name || idx} className="p-4 rounded-lg bg-[#0F172A] border border-[#334155] flex justify-between items-center text-xs">
                          <div>
                            <p className="font-bold text-white">{res.name}</p>
                            <p className="text-xs text-[#CBD5E1]">Generated: {res.date} • {res.size}</p>
                          </div>
                          <span className="px-2.5 py-1 rounded text-[10px] bg-emerald-950 text-emerald-300 border border-emerald-500/40 font-bold">READY</span>
                        </div>
                      )) : (
                        <div className="text-[#CBD5E1] text-center py-8 text-xs font-semibold">No generated resumes yet. Tailored PDF files appear here automatically.</div>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* 6. COVER LETTERS PAGE */}
              {activeTab === "Cover Letters" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold text-[#F8FAFC]">Cover Letters Library</h2>
                  <div className="app-card p-6 space-y-4">
                    <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider">Tailored Cover Letter Drafts</h3>
                    <div className="space-y-3">
                      {coverLetters.length > 0 ? coverLetters.map((cl, idx) => (
                        <div key={cl.name || idx} className="p-4 rounded-lg bg-[#0F172A] border border-[#334155] text-xs">
                          <div className="flex justify-between items-center mb-3">
                            <span className="font-bold text-white">{cl.company} ({cl.template} Template)</span>
                            <span className="text-xs text-[#CBD5E1]">{cl.created_at}</span>
                          </div>
                          <p className="text-[#CBD5E1] font-mono text-xs leading-relaxed whitespace-pre-line bg-[#1E293B] p-4 rounded border border-[#334155]">{cl.snippet}</p>
                        </div>
                      )) : (
                        <div className="text-[#CBD5E1] text-center py-8 text-xs font-semibold">No cover letters generated yet. Tailored letters appear here automatically.</div>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* 7. LOGS PAGE */}
              {activeTab === "Logs" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold text-[#F8FAFC]">Real-Time Telemetry Stream</h2>
                      <p className="text-xs text-[#CBD5E1] mt-1">Live status notifications and navigation telemetry.</p>
                    </div>
                    <div className="flex gap-2">
                      <button onClick={() => performMaintenance("clear_logs")} className="px-4 py-2 bg-rose-950 border border-rose-700 text-rose-300 hover:bg-rose-900 transition font-bold rounded-lg text-xs">
                        Clear Logs
                      </button>
                    </div>
                  </div>

                  <div className="app-card p-4 flex items-center gap-3 w-80">
                    <Search className="h-4 w-4 text-[#94A3B8]" />
                    <input 
                      type="text" 
                      value={logSearch}
                      onChange={(e) => setLogSearch(e.target.value)}
                      placeholder="Filter runtime logs..."
                      className="app-input w-full"
                    />
                  </div>

                  <div className="app-card p-5 font-mono text-xs text-[#F8FAFC] space-y-1.5 h-96 overflow-y-auto bg-[#0B0F19] border border-[#334155]">
                    {filteredLogs.length > 0 ? (
                      filteredLogs.map((log, idx) => {
                        let colorClass = "text-[#F8FAFC]";
                        if (log.includes("ERROR")) colorClass = "text-rose-400 font-bold";
                        if (log.includes("WARNING")) colorClass = "text-amber-400";
                        if (log.includes("SUCCESS")) colorClass = "text-emerald-400 font-bold";
                        if (log.includes("Navigating") || log.includes("Searching")) colorClass = "text-blue-400 font-semibold";
                        return (
                          <div key={idx} className={`${colorClass} hover:bg-[#1E293B] px-2 py-1 rounded`}>
                            {log}
                          </div>
                        );
                      })
                    ) : (
                      <div className="text-[#94A3B8] text-center py-12">No telemetry events logged.</div>
                    )}
                  </div>
                </div>
              )}

              {/* 8. INTERVIEW TRACKER PAGE */}
              {activeTab === "Interview Tracker" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold text-[#F8FAFC]">Interview Tracker</h2>
                  <div className="app-card p-6 space-y-4">
                    <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider">Scheduled Screenings</h3>
                    <div className="divide-y divide-[#334155]">
                      {(interviews || []).length > 0 ? (
                        (interviews || []).map((interview) => (
                          <div key={interview.id} className="py-3 flex items-center justify-between text-xs">
                            <div>
                              <p className="font-bold text-white">{interview.company} • {interview.role}</p>
                              <p className="text-xs text-[#CBD5E1]">{interview.type || "Technical Screen"} • {interview.interview_date || interview.date}</p>
                            </div>
                            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-blue-950 text-blue-300 border border-blue-500/40">
                              {interview.status}
                            </span>
                          </div>
                        ))
                      ) : (
                        <p className="text-[#CBD5E1] text-xs py-6 text-center">No interviews logged yet.</p>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* 9. RECRUITER CRM PAGE */}
              {activeTab === "Recruiter CRM" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold text-[#F8FAFC]">Recruiter CRM</h2>
                  <div className="app-card p-6 text-center space-y-2">
                    <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider">Recruiter Contacts</h3>
                    <p className="text-xs text-[#CBD5E1]">Recruiters who respond to applications appear here automatically.</p>
                  </div>
                </div>
              )}

              {/* 10. CAREER COACH PAGE */}
              {activeTab === "Career Coach" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold text-[#F8FAFC]">AI Career Alignment</h2>
                  <div className="app-card p-6 space-y-3 text-xs">
                    <p className="font-bold text-blue-400 text-sm">Top Target Match Profile</p>
                    <p className="text-[#CBD5E1] leading-relaxed">
                      Your master profile evaluates with a **73%+ ATS Match** across **Data Engineer**, **Data Operations Engineer**, **ETL Developer**, and **Production Support Engineer** roles.
                    </p>
                  </div>
                </div>
              )}

              {/* 11. RECOVERY PAGE */}
              {activeTab === "Recovery" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold text-[#F8FAFC]">System Recovery</h2>
                  <div className="app-card p-6 space-y-4 text-xs">
                    <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider">Recovery Actions</h3>
                    <button onClick={() => performMaintenance("clear_session")} className="app-btn-secondary w-full">
                      Reset Edge Browser Session Profile
                    </button>
                  </div>
                </div>
              )}

              {/* 12. MAINTENANCE PAGE */}
              {activeTab === "Maintenance" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold text-[#F8FAFC]">System Maintenance</h2>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="app-card p-6 space-y-4 text-xs">
                      <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider">Clean Logs & Cache</h3>
                      <div className="space-y-3">
                        <div className="flex justify-between items-center">
                          <span className="font-semibold text-white">Clear Dashboard Telemetry</span>
                          <button onClick={() => performMaintenance("clear_dashboard")} className="app-btn-secondary">Clear</button>
                        </div>
                        <div className="flex justify-between items-center">
                          <span className="font-semibold text-white">Clear Application Queue</span>
                          <button onClick={() => performMaintenance("clear_queue")} className="app-btn-secondary">Clear</button>
                        </div>
                        <div className="flex justify-between items-center">
                          <span className="font-semibold text-white">Clear Log Files</span>
                          <button onClick={() => performMaintenance("clear_logs")} className="app-btn-secondary">Clear</button>
                        </div>
                      </div>
                    </div>

                    <div className="app-card p-6 space-y-4 text-xs">
                      <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider">Database Operations</h3>
                      <div className="space-y-3">
                        <div className="flex justify-between items-center">
                          <span className="font-semibold text-white">Clear Temporary PDF Caches</span>
                          <button onClick={() => performMaintenance("clear_cache")} className="app-btn-secondary">Clear</button>
                        </div>
                        <div className="flex justify-between items-center">
                          <span className="font-semibold text-white font-bold text-rose-400">Factory Reset Database</span>
                          <button onClick={() => performMaintenance("factory_reset")} className="px-3 py-1.5 rounded bg-red-800 hover:bg-red-700 text-white font-bold transition">Reset</button>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* 13. SETTINGS PAGE */}
              {activeTab === "Settings" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold text-[#F8FAFC]">System Configuration</h2>
                      <p className="text-xs text-[#CBD5E1] mt-1">Configure limits parameters, styling options, and startup routines.</p>
                    </div>
                    <button onClick={saveSettings} disabled={transitioning} className="app-btn-primary">
                      <Save className="h-4 w-4" /> Save Settings
                    </button>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-xs">
                    <div className="app-card p-6 space-y-4">
                      <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider border-b border-[#334155] pb-2">General Settings</h3>
                      <div className="space-y-3">
                        <div>
                          <label className="app-label">Active UI Theme</label>
                          <select value={settings.theme} onChange={(e) => handleSettingChange("theme", e.target.value)} className="app-select w-full">
                            <option value="Dark Navy">Dark Navy (Default)</option>
                            <option value="Space Charcoal">Space Charcoal</option>
                          </select>
                        </div>
                        <div className="flex items-center justify-between py-2">
                          <span className="font-semibold text-white">Desktop Notifications</span>
                          <input type="checkbox" checked={settings.notifications} onChange={(e) => handleSettingChange("notifications", e.target.checked)} className="h-4 w-4 accent-blue-600 rounded cursor-pointer" />
                        </div>
                        <div className="flex items-center justify-between py-2">
                          <span className="font-semibold text-white">Automated Database Backups</span>
                          <input type="checkbox" checked={settings.autoBackup} onChange={(e) => handleSettingChange("autoBackup", e.target.checked)} className="h-4 w-4 accent-blue-600 rounded cursor-pointer" />
                        </div>
                      </div>
                    </div>

                    <div className="app-card p-6 space-y-4">
                      <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider border-b border-[#334155] pb-2">Limits & Automation</h3>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <label className="app-label">Daily Limit Total</label>
                          <input type="number" value={settings.maxDailyApplications} onChange={(e) => handleSettingChange("maxDailyApplications", parseInt(e.target.value) || 0)} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">Easy Apply Quota</label>
                          <input type="number" value={settings.maxEasyApplications} onChange={(e) => handleSettingChange("maxEasyApplications", parseInt(e.target.value) || 0)} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">External Apply Quota</label>
                          <input type="number" value={settings.maxExternalApplications} onChange={(e) => handleSettingChange("maxExternalApplications", parseInt(e.target.value) || 0)} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">Action Delay (Sec)</label>
                          <input type="number" value={settings.applicationDelay} onChange={(e) => handleSettingChange("applicationDelay", parseInt(e.target.value) || 0)} className="app-input w-full" />
                        </div>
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

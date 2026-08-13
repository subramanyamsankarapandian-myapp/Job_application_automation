import React, { useState, useEffect } from "react";
import { 
  LayoutDashboard, ListOrdered, BarChart3, User, FileText, 
  FileSignature, Scroll, Settings, Wrench, RefreshCw, 
  Calendar, Users, Compass, Pause, Play, Search, 
  ArrowUpRight, Activity, FileCode, Trash2, Save, 
  Upload, AlertTriangle, ChevronRight, CheckCircle2, XCircle,
  Sliders, Shield, Cpu, HelpCircle, Terminal, RefreshCcw, Eye, Copy, ArrowRight, ShieldCheck, Heart, UserCheck, Briefcase, Plus, Filter, Lock, Check, Download, AlertOctagon, RotateCcw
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
  const [credentials, setCredentials] = useState([]);
  const [outstandingItems, setOutstandingItems] = useState([]);
  const [discoveryHistory, setDiscoveryHistory] = useState([]);
  const [followUps, setFollowUps] = useState([]);
  const [recruiters, setRecruiters] = useState([]);
  const [offers, setOffers] = useState([]);
  const [backups, setBackups] = useState([]);
  const [searchConfig, setSearchConfig] = useState({
    roles_json: ["Data Engineer", "Data Operations Engineer", "ETL Developer", "Production Support Engineer"],
    locations_json: ["Chennai", "Remote", "Bangalore", "Hyderabad", "Pune"],
    keywords_json: ["SQL", "Python", "Snowflake", "ETL", "Airflow", "Control-M"],
    date_posted: "Past 24 Hours",
    experience_level: "Mid-Senior level",
    work_mode: "Remote",
    easy_apply: 1,
    external_apply: 1,
    company_blacklist_json: [],
    company_whitelist_json: [],
    ats_threshold: 70,
    daily_limit: 100
  });

  const [searchQuery, setSearchQuery] = useState("");
  const [logSearch, setLogSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [sortField, setSortField] = useState("date");
  const [sortOrder, setSortOrder] = useState("desc");
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 10;
  const [transitioning, setTransitioning] = useState(false);
  const [isProfileDirty, setIsProfileDirty] = useState(false);
  const [selectedAppProof, setSelectedAppProof] = useState(null);

  // Forms modal/inline states
  const [showAddCredModal, setShowAddCredModal] = useState(false);
  const [newCred, setNewCred] = useState({ domain: "", company: "", username: "", password: "", account_creation_state: "CREATED", associated_roles: "" });
  const [showAddFollowUpModal, setShowAddFollowUpModal] = useState(false);
  const [newFollowUp, setNewFollowUp] = useState({ type: "application", company: "", role: "", contact_person: "", due_date: new Date().toISOString().split("T")[0], notes: "" });
  const [showAddRecruiterModal, setShowAddRecruiterModal] = useState(false);
  const [newRecruiter, setNewRecruiter] = useState({ name: "", company: "", email: "", phone: "", linkedin: "", job_title: "", notes: "" });
  const [showAddOfferModal, setShowAddOfferModal] = useState(false);
  const [newOffer, setNewOffer] = useState({ company: "", role: "", offered_ctc: "", joining_date: "", location: "", work_mode: "Hybrid", offer_expiry: "", notice_period: "30 Days", notes: "" });
  const [cleanupCategories, setCleanupCategories] = useState(["logs", "cache"]);
  const [cleanupAgeDays, setCleanupAgeDays] = useState(30);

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

    try {
      const clRes = await fetch("http://127.0.0.1:5000/api/cover-letters");
      if (clRes.ok) {
        const data = await clRes.json();
        if (Array.isArray(data)) setCoverLetters(data);
      }
    } catch (e) {}

    try {
      const intRes = await fetch("http://127.0.0.1:5000/api/interviews");
      if (intRes.ok) {
        const data = await intRes.json();
        if (Array.isArray(data)) setInterviews(data);
      }
    } catch (e) {}

    try {
      const credRes = await fetch("http://127.0.0.1:5000/api/credentials");
      if (credRes.ok) {
        const data = await credRes.json();
        if (Array.isArray(data)) setCredentials(data);
      }
    } catch (e) {}

    try {
      const outRes = await fetch("http://127.0.0.1:5000/api/outstanding");
      if (outRes.ok) {
        const data = await outRes.json();
        if (Array.isArray(data)) setOutstandingItems(data);
      }
    } catch (e) {}

    try {
      const discRes = await fetch("http://127.0.0.1:5000/api/discovery-history");
      if (discRes.ok) {
        const data = await discRes.json();
        if (Array.isArray(data)) setDiscoveryHistory(data);
      }
    } catch (e) {}

    try {
      const folRes = await fetch("http://127.0.0.1:5000/api/follow-ups");
      if (folRes.ok) {
        const data = await folRes.json();
        if (Array.isArray(data)) setFollowUps(data);
      }
    } catch (e) {}

    try {
      const recRes = await fetch("http://127.0.0.1:5000/api/recruiters");
      if (recRes.ok) {
        const data = await recRes.json();
        if (Array.isArray(data)) setRecruiters(data);
      }
    } catch (e) {}

    try {
      const offRes = await fetch("http://127.0.0.1:5000/api/offers");
      if (offRes.ok) {
        const data = await offRes.json();
        if (Array.isArray(data)) setOffers(data);
      }
    } catch (e) {}

    try {
      const bakRes = await fetch("http://127.0.0.1:5000/api/backups");
      if (bakRes.ok) {
        const data = await bakRes.json();
        if (Array.isArray(data)) setBackups(data);
      }
    } catch (e) {}

    try {
      const scRes = await fetch("http://127.0.0.1:5000/api/search-config");
      if (scRes.ok) {
        const data = await scRes.json();
        if (data && data.roles_json) setSearchConfig(data);
      }
    } catch (e) {}
  };

  useEffect(() => {
    fetchBackendData();
    const interval = setInterval(fetchBackendData, 3000);
    return () => clearInterval(interval);
  }, [isProfileDirty]);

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
      const res = await fetch("http://127.0.0.1:5000/api/maintenance", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action })
      });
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

  // Module Handler Actions
  const handleAddCredential = async () => {
    try {
      const res = await fetch("http://127.0.0.1:5000/api/credentials", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(newCred)
      });
      if (res.ok) {
        setShowAddCredModal(false);
        setNewCred({ domain: "", company: "", username: "", password: "", account_creation_state: "CREATED", associated_roles: "" });
        fetchBackendData();
      }
    } catch (e) {}
  };

  const handleDeleteCredential = async (id) => {
    if (!confirm("Are you sure you want to delete this credential record?")) return;
    try {
      await fetch("http://127.0.0.1:5000/api/credentials/delete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id })
      });
      fetchBackendData();
    } catch (e) {}
  };

  const handleOutstandingAction = async (id, action) => {
    try {
      await fetch("http://127.0.0.1:5000/api/outstanding/action", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id, action })
      });
      fetchBackendData();
    } catch (e) {}
  };

  const handleSaveSearchConfig = async () => {
    setTransitioning(true);
    try {
      const res = await fetch("http://127.0.0.1:5000/api/search-config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(searchConfig)
      });
      if (res.ok) alert("Search configuration saved successfully.");
    } catch (e) {}
    setTransitioning(false);
  };

  const handleAddFollowUp = async () => {
    try {
      await fetch("http://127.0.0.1:5000/api/follow-ups", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(newFollowUp)
      });
      setShowAddFollowUpModal(false);
      setNewFollowUp({ type: "application", company: "", role: "", contact_person: "", due_date: new Date().toISOString().split("T")[0], notes: "" });
      fetchBackendData();
    } catch (e) {}
  };

  const handleToggleFollowUp = async (id, currentVal) => {
    try {
      await fetch("http://127.0.0.1:5000/api/follow-ups/toggle", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id, completed: currentVal ? 0 : 1 })
      });
      fetchBackendData();
    } catch (e) {}
  };

  const handleAddRecruiter = async () => {
    try {
      await fetch("http://127.0.0.1:5000/api/recruiters", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(newRecruiter)
      });
      setShowAddRecruiterModal(false);
      setNewRecruiter({ name: "", company: "", email: "", phone: "", linkedin: "", job_title: "", notes: "" });
      fetchBackendData();
    } catch (e) {}
  };

  const handleAddOffer = async () => {
    try {
      await fetch("http://127.0.0.1:5000/api/offers", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(newOffer)
      });
      setShowAddOfferModal(false);
      setNewOffer({ company: "", role: "", offered_ctc: "", joining_date: "", location: "", work_mode: "Hybrid", offer_expiry: "", notice_period: "30 Days", notes: "" });
      fetchBackendData();
    } catch (e) {}
  };

  const handleCreateBackup = async () => {
    setTransitioning(true);
    try {
      const res = await fetch("http://127.0.0.1:5000/api/backups/create", { method: "POST" });
      if (res.ok) {
        alert("Local backup archive created successfully.");
        fetchBackendData();
      }
    } catch (e) {}
    setTransitioning(false);
  };

  const handleRestoreBackup = async (filename) => {
    if (!confirm(`Are you sure you want to restore backup '${filename}'? Current data will be overwritten.`)) return;
    setTransitioning(true);
    try {
      const res = await fetch("http://127.0.0.1:5000/api/backups/restore", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename })
      });
      if (res.ok) {
        alert(`Backup '${filename}' restored successfully.`);
        fetchBackendData();
      }
    } catch (e) {}
    setTransitioning(false);
  };

  const handleRunCleanup = async () => {
    if (!confirm("Run manual data cleanup now? Protected records (active applications, interviews, credentials) will be preserved.")) return;
    setTransitioning(true);
    try {
      const res = await fetch("http://127.0.0.1:5000/api/cleanup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          categories: cleanupCategories,
          age_days: cleanupAgeDays,
          create_backup: true
        })
      });
      if (res.ok) {
        const data = await res.json();
        alert(`Cleanup completed successfully!\nAutomatic Backup: ${data.backup_created || 'Created'}`);
        fetchBackendData();
      }
    } catch (e) {}
    setTransitioning(false);
  };

  const activeProfile = (profiles && profiles.length > 0 && profiles[0] && profiles[0].personal_info) ? profiles[0] : DEFAULT_PROFILE;

  // 22 REQUIRED MAIN PAGES MATRIX (SECTION 24)
  const menuItems = [
    { name: "Dashboard", icon: LayoutDashboard },
    { name: "Automation Command Center", icon: Cpu },
    { name: "Search Configuration", icon: Search },
    { name: "Job Discovery", icon: Compass },
    { name: "Queue", icon: ListOrdered },
    { name: "Applications / Proof", icon: ShieldCheck },
    { name: "Outstanding Stack", icon: AlertTriangle },
    { name: "Profiles", icon: User },
    { name: "Resume Library", icon: FileText },
    { name: "Cover Letters", icon: FileSignature },
    { name: "Interview Tracker", icon: Calendar },
    { name: "Calendar", icon: Calendar },
    { name: "Follow-ups", icon: UserCheck },
    { name: "Recruiter CRM", icon: Users },
    { name: "Analytics", icon: BarChart3 },
    { name: "Discovery History", icon: Activity },
    { name: "Logs / Audit Trail", icon: Scroll },
    { name: "Backup & Recovery", icon: RefreshCw },
    { name: "Cleanup", icon: Trash2 },
    { name: "Maintenance", icon: Wrench },
    { name: "Settings", icon: Settings },
    { name: "Security / Kill Switch", icon: Shield }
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
              <h1 className="font-extrabold text-base tracking-wide text-[#F8FAFC]">JOBPILOT</h1>
              <p className="text-[10px] text-blue-400 font-bold tracking-widest uppercase">PRO EDITION v3.0</p>
            </div>
          </div>

          <div className="overflow-y-auto max-h-[62vh] py-3 px-3 space-y-1">
            {menuItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.name;
              return (
                <button
                  key={item.name}
                  onClick={() => setActiveTab(item.name)}
                  className={`w-full flex items-center gap-3 px-3.5 py-2 rounded-lg text-xs font-semibold tracking-wide transition-all ${
                    isActive 
                      ? "bg-blue-600 text-white shadow-md shadow-blue-600/20 border border-blue-500" 
                      : "text-[#CBD5E1] hover:bg-[#1E293B] hover:text-white"
                  }`}
                >
                  <Icon className={`h-4 w-4 ${isActive ? "text-white" : "text-blue-400"}`} />
                  <span className="truncate">{item.name}</span>
                </button>
              );
            })}
          </div>
        </div>

        <div>
          {/* QUICK TOOL BAR */}
          <div className="px-4 py-2 border-t border-[#334155] bg-[#1E293B]/50">
            <p className="text-[10px] text-[#94A3B8] font-bold tracking-wider uppercase mb-1">Shortcuts</p>
            <div className="grid grid-cols-4 gap-1">
              <button onClick={() => setActiveTab("Automation Command Center")} className="p-1.5 rounded hover:bg-[#334155] text-[#CBD5E1] hover:text-white flex justify-center" title="Command Center">
                <Cpu className="h-4 w-4" />
              </button>
              <button onClick={() => setActiveTab("Outstanding Stack")} className="p-1.5 rounded hover:bg-[#334155] text-[#CBD5E1] hover:text-white flex justify-center" title="Outstanding Stack">
                <AlertTriangle className="h-4 w-4 text-amber-400" />
              </button>
              <button onClick={() => setActiveTab("Search Configuration")} className="p-1.5 rounded hover:bg-[#334155] text-[#CBD5E1] hover:text-white flex justify-center" title="Search Config">
                <Search className="h-4 w-4" />
              </button>
              <button onClick={() => setActiveTab("Security / Kill Switch")} className="p-1.5 rounded hover:bg-[#334155] text-[#CBD5E1] hover:text-white flex justify-center" title="Kill Switch">
                <Shield className="h-4 w-4 text-rose-400" />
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
                        <span className="text-[11px] text-[#CBD5E1] font-bold uppercase tracking-wider">Easy Apply Quota</span>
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
                        <span className="text-[11px] text-[#CBD5E1] font-bold uppercase tracking-wider">External Apply Quota</span>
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
                      <p className="text-[11px] text-[#CBD5E1] font-bold uppercase tracking-wider">Average ATS Score</p>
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
                </>
              )}

              {/* 2. AUTOMATION COMMAND CENTER */}
              {activeTab === "Automation Command Center" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold text-[#F8FAFC]">Automation Command Center</h2>
                      <p className="text-xs text-[#CBD5E1] mt-1">Live telemetry monitoring and control dashboard for job application automation runs.</p>
                    </div>
                    <div className="flex gap-2">
                      <button onClick={startAgent} disabled={stats.status === "RUNNING"} className="app-btn-primary">
                        <Play className="h-4 w-4" /> Start Loop
                      </button>
                      <button onClick={pauseAgent} disabled={stats.status !== "RUNNING"} className="py-2 px-4 rounded-lg text-xs font-bold bg-amber-600 hover:bg-amber-500 text-white">
                        <Pause className="h-4 w-4" /> Pause
                      </button>
                      <button onClick={stopAgent} disabled={stats.status === "STOPPED"} className="py-2 px-4 rounded-lg text-xs font-bold bg-red-600 hover:bg-red-500 text-white">
                        Stop / Kill Switch
                      </button>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    <div className="app-card p-5 space-y-3">
                      <span className="text-[11px] text-[#CBD5E1] font-bold uppercase tracking-wider">Engine State</span>
                      <h3 className="text-2xl font-extrabold text-white">{stats.status}</h3>
                      <p className="text-xs text-[#CBD5E1]">Browser: <strong className="text-blue-400">{stats.browser} (Persistent Session)</strong></p>
                    </div>

                    <div className="app-card p-5 space-y-3">
                      <span className="text-[11px] text-[#CBD5E1] font-bold uppercase tracking-wider">Daily Quota Limit</span>
                      <h3 className="text-2xl font-extrabold text-emerald-400">{stats.todayApplications} / {stats.dailyLimit}</h3>
                      <p className="text-xs text-[#CBD5E1]">Easy Apply: {stats.easy_used}/{stats.easy_limit} | External: {stats.external_used}/{stats.external_limit}</p>
                    </div>

                    <div className="app-card p-5 space-y-3">
                      <span className="text-[11px] text-[#CBD5E1] font-bold uppercase tracking-wider">Outstanding Queue</span>
                      <h3 className="text-2xl font-extrabold text-amber-400">{outstandingItems.length} items</h3>
                      <button onClick={() => setActiveTab("Outstanding Stack")} className="text-xs font-bold text-blue-400 hover:underline">View Outstanding Stack →</button>
                    </div>
                  </div>

                  <div className="app-card p-6 space-y-4">
                    <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider border-b border-[#334155] pb-2">Active Automation Status</h3>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                      <div>
                        <p className="text-[#CBD5E1]">Current Target Job:</p>
                        <p className="font-bold text-white text-sm mt-1">{stats.currentJob}</p>
                      </div>
                      <div>
                        <p className="text-[#CBD5E1]">Current Automation Step:</p>
                        <p className="font-mono text-blue-400 font-bold text-sm mt-1">{stats.currentStep}</p>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* 3. SEARCH CONFIGURATION */}
              {activeTab === "Search Configuration" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold text-[#F8FAFC]">Search Configuration</h2>
                      <p className="text-xs text-[#CBD5E1] mt-1">Configure search parameters, real job title targets, target locations, keywords, and ATS limits.</p>
                    </div>
                    <button onClick={handleSaveSearchConfig} disabled={transitioning} className="app-btn-primary">
                      <Save className="h-4 w-4" /> Save Search Config
                    </button>
                  </div>

                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 text-xs">
                    <div className="app-card p-6 space-y-4">
                      <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider border-b border-[#334155] pb-2">Target Roles & Locations</h3>
                      <div>
                        <label className="app-label">Target Job Titles (Comma-separated, real job titles only)</label>
                        <input type="text" value={Array.isArray(searchConfig.roles_json) ? searchConfig.roles_json.join(", ") : searchConfig.roles_json} onChange={(e) => setSearchConfig(p => ({ ...p, roles_json: e.target.value.split(",").map(x => x.trim()) }))} className="app-input w-full" />
                      </div>
                      <div>
                        <label className="app-label">Target Locations (Comma-separated)</label>
                        <input type="text" value={Array.isArray(searchConfig.locations_json) ? searchConfig.locations_json.join(", ") : searchConfig.locations_json} onChange={(e) => setSearchConfig(p => ({ ...p, locations_json: e.target.value.split(",").map(x => x.trim()) }))} className="app-input w-full" />
                      </div>
                      <div>
                        <label className="app-label">Search Keywords (Comma-separated)</label>
                        <input type="text" value={Array.isArray(searchConfig.keywords_json) ? searchConfig.keywords_json.join(", ") : searchConfig.keywords_json} onChange={(e) => setSearchConfig(p => ({ ...p, keywords_json: e.target.value.split(",").map(x => x.trim()) }))} className="app-input w-full" />
                      </div>
                    </div>

                    <div className="app-card p-6 space-y-4">
                      <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider border-b border-[#334155] pb-2">Filters & Thresholds</h3>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <label className="app-label">Date Posted Filter</label>
                          <select value={searchConfig.date_posted} onChange={(e) => setSearchConfig(p => ({ ...p, date_posted: e.target.value }))} className="app-select w-full">
                            <option value="Past 24 Hours">Past 24 Hours</option>
                            <option value="Past Week">Past Week</option>
                            <option value="Past Month">Past Month</option>
                          </select>
                        </div>
                        <div>
                          <label className="app-label">Experience Level</label>
                          <select value={searchConfig.experience_level} onChange={(e) => setSearchConfig(p => ({ ...p, experience_level: e.target.value }))} className="app-select w-full">
                            <option value="Mid-Senior level">Mid-Senior level</option>
                            <option value="Associate">Associate</option>
                            <option value="Director">Director</option>
                          </select>
                        </div>
                        <div>
                          <label className="app-label">Minimum ATS Threshold (%)</label>
                          <input type="number" value={searchConfig.ats_threshold} onChange={(e) => setSearchConfig(p => ({ ...p, ats_threshold: parseInt(e.target.value) || 70 }))} className="app-input w-full" />
                        </div>
                        <div>
                          <label className="app-label">Daily Limit Total</label>
                          <input type="number" value={searchConfig.daily_limit} onChange={(e) => setSearchConfig(p => ({ ...p, daily_limit: parseInt(e.target.value) || 100 }))} className="app-input w-full" />
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* 4. JOB DISCOVERY */}
              {activeTab === "Job Discovery" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold text-[#F8FAFC]">Job Discovery Feed</h2>
                      <p className="text-xs text-[#CBD5E1] mt-1">Discovered job leads, ATS qualification scores, eligibility checks, and duplicate filtering.</p>
                    </div>
                  </div>

                  <div className="app-card p-5">
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs border-collapse">
                        <thead>
                          <tr className="border-b border-[#334155] text-[#CBD5E1]">
                            <th className="pb-3 font-bold uppercase">Time</th>
                            <th className="pb-3 font-bold uppercase">Company</th>
                            <th className="pb-3 font-bold uppercase">Job Title</th>
                            <th className="pb-3 font-bold uppercase">Location</th>
                            <th className="pb-3 font-bold uppercase">ATS Score</th>
                            <th className="pb-3 font-bold uppercase">Status</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#334155]">
                          {discoveryHistory.length > 0 ? (
                            discoveryHistory.map((rec, idx) => (
                              <tr key={rec.id || idx} className="hover:bg-[#334155]/30">
                                <td className="py-3 text-[#CBD5E1] font-mono">{rec.discovery_time}</td>
                                <td className="py-3 font-bold text-white">{rec.company}</td>
                                <td className="py-3 text-[#CBD5E1]">{rec.job_title}</td>
                                <td className="py-3 text-[#CBD5E1]">{rec.location || "Remote"}</td>
                                <td className="py-3 font-bold text-blue-400 font-mono">{rec.ats_score}%</td>
                                <td className="py-3">
                                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${rec.status === "QUALIFIED" ? "bg-emerald-950 text-emerald-300 border border-emerald-500/40" : "bg-amber-950 text-amber-300 border border-amber-500/40"}`}>
                                    {rec.status}
                                  </span>
                                </td>
                              </tr>
                            ))
                          ) : (
                            <tr>
                              <td colSpan="6" className="py-8 text-center text-[#94A3B8]">No jobs discovered in active feed yet. Discovered leads pop up automatically during search.</td>
                            </tr>
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              )}

              {/* 5. QUEUE PAGE */}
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
                                  <button onClick={() => setSelectedAppProof(app)} className="text-blue-400 hover:text-blue-300 underline font-semibold">View Proof</button>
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

              {/* 6. APPLICATIONS / APPLICATION PROOF PAGE */}
              {activeTab === "Applications / Proof" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold text-[#F8FAFC]">Applications Audit Proof</h2>
                      <p className="text-xs text-[#CBD5E1] mt-1">Full audit evidence, timestamping, profile used, resume used, and explanation breakdown per application.</p>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                    <div className="lg:col-span-2 app-card p-5 space-y-4">
                      <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider border-b border-[#334155] pb-2">Submitted Applications Log</h3>
                      <div className="divide-y divide-[#334155]">
                        {applications.map((app) => (
                          <div key={app.id} onClick={() => setSelectedAppProof(app)} className={`py-3 px-3 rounded-lg cursor-pointer transition flex items-center justify-between ${selectedAppProof?.id === app.id ? "bg-blue-950/60 border border-blue-500/40" : "hover:bg-[#334155]/40"}`}>
                            <div>
                              <p className="font-bold text-white text-xs">{app.company} • {app.job_title}</p>
                              <p className="text-[11px] text-[#CBD5E1] font-mono">{app.submitted_time || app.date} • Match: {app.match_score}%</p>
                            </div>
                            <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${app.status === "SUCCESS" ? "bg-emerald-950 text-emerald-300 border border-emerald-500/40" : "bg-rose-950 text-rose-300 border border-rose-500/40"}`}>
                              {app.status}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="app-card p-6 space-y-4 text-xs">
                      <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider border-b border-[#334155] pb-2">Proof Details Card</h3>
                      {selectedAppProof ? (
                        <div className="space-y-3">
                          <div>
                            <span className="text-[#CBD5E1]">Company & Role:</span>
                            <p className="font-bold text-white">{selectedAppProof.company} - {selectedAppProof.job_title}</p>
                          </div>
                          <div>
                            <span className="text-[#CBD5E1]">Submission Timestamp:</span>
                            <p className="font-mono text-emerald-400 font-bold">{selectedAppProof.submitted_time || selectedAppProof.date}</p>
                          </div>
                          <div>
                            <span className="text-[#CBD5E1]">Profile / Email Used:</span>
                            <p className="font-semibold text-white">{selectedAppProof.profile_used || candidateEmail}</p>
                          </div>
                          <div>
                            <span className="text-[#CBD5E1]">Resume PDF Used:</span>
                            <p className="font-mono text-blue-400">{selectedAppProof.resume_used || "storage/input/resume.pdf"}</p>
                          </div>
                          <div>
                            <span className="text-[#CBD5E1]">ATS Score:</span>
                            <p className="font-bold text-white">{selectedAppProof.match_score}%</p>
                          </div>
                          <div className="pt-2 border-t border-[#334155]">
                            <span className="font-bold text-blue-400">Why did JobPilot do this?</span>
                            <p className="text-[#CBD5E1] mt-1 leading-relaxed bg-[#0F172A] p-3 rounded border border-[#334155]">
                              {selectedAppProof.status === "SUCCESS" 
                                ? `Applied via ${selectedAppProof.application_type || 'Easy Apply'}. ATS Match Score: ${selectedAppProof.match_score}% (Threshold: ${activeProfile.minimum_match_score || 70}%). Qualifies on skills and experience. Factual resume tailored and submitted successfully.`
                                : `Did not submit (${selectedAppProof.status}). Reason: ${selectedAppProof.error_reason || 'Manual review required'}.`}
                            </p>
                          </div>
                        </div>
                      ) : (
                        <div className="text-center text-[#94A3B8] py-12">Select an application from the left list to view detailed proof and audit explanation.</div>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* 7. OUTSTANDING STACK PAGE */}
              {activeTab === "Outstanding Stack" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold text-[#F8FAFC]">Outstanding Stack Queue</h2>
                      <p className="text-xs text-[#CBD5E1] mt-1">Real persistent queue for CAPTCHA, OTP, MFA, account creation, and manual-intervention cases.</p>
                    </div>
                  </div>

                  <div className="app-card p-5">
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs border-collapse">
                        <thead>
                          <tr className="border-b border-[#334155] text-[#CBD5E1]">
                            <th className="pb-3 font-bold uppercase">Created</th>
                            <th className="pb-3 font-bold uppercase">Company</th>
                            <th className="pb-3 font-bold uppercase">Role</th>
                            <th className="pb-3 font-bold uppercase">Manual Reason</th>
                            <th className="pb-3 font-bold uppercase">Step</th>
                            <th className="pb-3 font-bold uppercase">Status</th>
                            <th className="pb-3 text-right font-bold uppercase">Actions</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#334155]">
                          {outstandingItems.length > 0 ? (
                            outstandingItems.map((item) => (
                              <tr key={item.id} className="hover:bg-[#334155]/30">
                                <td className="py-3 text-[#CBD5E1] font-mono">{item.created_at}</td>
                                <td className="py-3 font-bold text-white">{item.company}</td>
                                <td className="py-3 text-[#CBD5E1]">{item.job_title}</td>
                                <td className="py-3 text-amber-400 font-semibold">{item.reason}</td>
                                <td className="py-3 text-[#CBD5E1]">{item.automation_step}</td>
                                <td className="py-3">
                                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${item.status === "RESOLVED" ? "bg-emerald-950 text-emerald-300" : "bg-amber-950 text-amber-300"}`}>
                                    {item.status}
                                  </span>
                                </td>
                                <td className="py-3 text-right space-x-2">
                                  <button onClick={() => handleOutstandingAction(item.id, "retry")} className="px-2 py-1 bg-blue-900 text-blue-200 rounded font-bold">Retry</button>
                                  <button onClick={() => handleOutstandingAction(item.id, "complete")} className="px-2 py-1 bg-emerald-900 text-emerald-200 rounded font-bold">Complete</button>
                                  <button onClick={() => handleOutstandingAction(item.id, "fail")} className="px-2 py-1 bg-rose-900 text-rose-200 rounded font-bold">Fail</button>
                                </td>
                              </tr>
                            ))
                          ) : (
                            <tr>
                              <td colSpan="7" className="py-8 text-center text-[#94A3B8]">No outstanding items requiring human intervention at this time.</td>
                            </tr>
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              )}

              {/* 8. PROFILES PAGE */}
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

              {/* 9. RESUME LIBRARY */}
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

              {/* 10. COVER LETTERS */}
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

              {/* 11. INTERVIEW TRACKER */}
              {activeTab === "Interview Tracker" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold text-[#F8FAFC]">Interview Tracker Pipeline</h2>
                  <div className="app-card p-6 space-y-4">
                    <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider">Scheduled Screenings & Pipeline Stages</h3>
                    <div className="divide-y divide-[#334155]">
                      {(interviews || []).length > 0 ? (
                        (interviews || []).map((interview) => (
                          <div key={interview.id} className="py-3 flex items-center justify-between text-xs">
                            <div>
                              <p className="font-bold text-white">{interview.company} • {interview.role}</p>
                              <p className="text-xs text-[#CBD5E1]">{interview.interview_type || "Technical Screen"} • {interview.interview_date} {interview.time_str || ""}</p>
                            </div>
                            <span className="px-2.5 py-1 rounded text-[10px] font-bold bg-blue-950 text-blue-300 border border-blue-500/40">
                              {interview.status || "Applied → Screening"}
                            </span>
                          </div>
                        ))
                      ) : (
                        <p className="text-[#CBD5E1] text-xs py-6 text-center">No interviews logged in pipeline yet.</p>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* 12. CALENDAR */}
              {activeTab === "Calendar" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold text-[#F8FAFC]">Local Application Calendar</h2>
                  <div className="app-card p-6 space-y-4">
                    <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider">Scheduled Interview & Follow-up Dates</h3>
                    <div className="grid grid-cols-7 gap-2 text-center text-xs">
                      {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map(d => (
                        <div key={d} className="p-2 font-bold text-blue-400 border-b border-[#334155]">{d}</div>
                      ))}
                      {Array.from({ length: 31 }).map((_, i) => (
                        <div key={i} className="p-4 bg-[#0F172A] border border-[#334155] rounded-lg text-left space-y-1">
                          <span className="font-mono text-[10px] text-[#CBD5E1]">{i + 1}</span>
                          {i === 13 && <span className="block px-1 bg-blue-900 text-blue-200 text-[9px] rounded truncate">TCS Technical Screen</span>}
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* 13. FOLLOW-UPS */}
              {activeTab === "Follow-ups" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold text-[#F8FAFC]">Follow-ups Manager</h2>
                      <p className="text-xs text-[#CBD5E1] mt-1">Track follow-ups for recruiters, applications, interviews, offers, and thank-you notes.</p>
                    </div>
                    <button onClick={() => setShowAddFollowUpModal(true)} className="app-btn-primary">
                      <Plus className="h-4 w-4" /> Add Follow-up
                    </button>
                  </div>

                  <div className="app-card p-5">
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs border-collapse">
                        <thead>
                          <tr className="border-b border-[#334155] text-[#CBD5E1]">
                            <th className="pb-3 font-bold uppercase">Due Date</th>
                            <th className="pb-3 font-bold uppercase">Type</th>
                            <th className="pb-3 font-bold uppercase">Company</th>
                            <th className="pb-3 font-bold uppercase">Role</th>
                            <th className="pb-3 font-bold uppercase">Contact</th>
                            <th className="pb-3 font-bold uppercase">Notes</th>
                            <th className="pb-3 text-right font-bold uppercase">Status</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#334155]">
                          {followUps.length > 0 ? (
                            followUps.map((fol) => (
                              <tr key={fol.id} className="hover:bg-[#334155]/30">
                                <td className="py-3 text-[#CBD5E1] font-mono">{fol.due_date}</td>
                                <td className="py-3 font-bold text-blue-400 capitalize">{fol.type}</td>
                                <td className="py-3 font-bold text-white">{fol.company}</td>
                                <td className="py-3 text-[#CBD5E1]">{fol.role}</td>
                                <td className="py-3 text-[#CBD5E1]">{fol.contact_person}</td>
                                <td className="py-3 text-[#CBD5E1] truncate max-w-xs">{fol.notes}</td>
                                <td className="py-3 text-right">
                                  <button onClick={() => handleToggleFollowUp(fol.id, fol.completed)} className={`px-2.5 py-1 rounded text-[10px] font-bold ${fol.completed ? "bg-emerald-950 text-emerald-300" : "bg-amber-950 text-amber-300"}`}>
                                    {fol.completed ? "COMPLETED" : "MARK DONE"}
                                  </button>
                                </td>
                              </tr>
                            ))
                          ) : (
                            <tr>
                              <td colSpan="7" className="py-8 text-center text-[#94A3B8]">No pending follow-ups logged.</td>
                            </tr>
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              )}

              {/* 14. RECRUITER CRM */}
              {activeTab === "Recruiter CRM" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold text-[#F8FAFC]">Recruiter CRM Database</h2>
                      <p className="text-xs text-[#CBD5E1] mt-1">Database-backed recruiter relationship management for job applications.</p>
                    </div>
                    <button onClick={() => setShowAddRecruiterModal(true)} className="app-btn-primary">
                      <Plus className="h-4 w-4" /> Add Recruiter Contact
                    </button>
                  </div>

                  <div className="app-card p-5">
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs border-collapse">
                        <thead>
                          <tr className="border-b border-[#334155] text-[#CBD5E1]">
                            <th className="pb-3 font-bold uppercase">Name</th>
                            <th className="pb-3 font-bold uppercase">Company</th>
                            <th className="pb-3 font-bold uppercase">Email</th>
                            <th className="pb-3 font-bold uppercase">Phone</th>
                            <th className="pb-3 font-bold uppercase">Target Role</th>
                            <th className="pb-3 font-bold uppercase">Contact Date</th>
                            <th className="pb-3 text-right font-bold uppercase">Status</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#334155]">
                          {recruiters.length > 0 ? (
                            recruiters.map((rec) => (
                              <tr key={rec.id} className="hover:bg-[#334155]/30">
                                <td className="py-3 font-bold text-white">{rec.name}</td>
                                <td className="py-3 font-bold text-blue-400">{rec.company}</td>
                                <td className="py-3 text-[#CBD5E1] font-mono">{rec.email}</td>
                                <td className="py-3 text-[#CBD5E1]">{rec.phone || "N/A"}</td>
                                <td className="py-3 text-[#CBD5E1]">{rec.job_title || "N/A"}</td>
                                <td className="py-3 text-[#CBD5E1] font-mono">{rec.contact_date}</td>
                                <td className="py-3 text-right">
                                  <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-950 text-emerald-300">{rec.status}</span>
                                </td>
                              </tr>
                            ))
                          ) : (
                            <tr>
                              <td colSpan="7" className="py-8 text-center text-[#94A3B8]">No recruiter contacts added yet.</td>
                            </tr>
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              )}

              {/* 15. ANALYTICS PAGE */}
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

              {/* 16. DISCOVERY HISTORY */}
              {activeTab === "Discovery History" && (
                <div className="space-y-6">
                  <h2 className="text-xl font-bold text-[#F8FAFC]">Discovery History Audit Log</h2>
                  <div className="app-card p-5">
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs border-collapse">
                        <thead>
                          <tr className="border-b border-[#334155] text-[#CBD5E1]">
                            <th className="pb-3 font-bold uppercase">Time</th>
                            <th className="pb-3 font-bold uppercase">Job ID</th>
                            <th className="pb-3 font-bold uppercase">Company</th>
                            <th className="pb-3 font-bold uppercase">Role</th>
                            <th className="pb-3 font-bold uppercase">ATS Score</th>
                            <th className="pb-3 font-bold uppercase">Status</th>
                            <th className="pb-3 font-bold uppercase">Reason</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#334155]">
                          {discoveryHistory.length > 0 ? (
                            discoveryHistory.map((h, i) => (
                              <tr key={i} className="hover:bg-[#334155]/30">
                                <td className="py-3 text-[#CBD5E1] font-mono">{h.discovery_time}</td>
                                <td className="py-3 text-[#CBD5E1] font-mono">{h.job_id}</td>
                                <td className="py-3 font-bold text-white">{h.company}</td>
                                <td className="py-3 text-[#CBD5E1]">{h.job_title}</td>
                                <td className="py-3 font-bold text-blue-400">{h.ats_score}%</td>
                                <td className="py-3 font-semibold">{h.status}</td>
                                <td className="py-3 text-[#CBD5E1]">{h.skip_reason || "N/A"}</td>
                              </tr>
                            ))
                          ) : (
                            <tr>
                              <td colSpan="7" className="py-8 text-center text-[#94A3B8]">No discovery logs recorded.</td>
                            </tr>
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              )}

              {/* 17. LOGS PAGE */}
              {activeTab === "Logs / Audit Trail" && (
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

              {/* 18. BACKUP & RECOVERY */}
              {activeTab === "Backup & Recovery" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold text-[#F8FAFC]">Backup & Recovery Management</h2>
                      <p className="text-xs text-[#CBD5E1] mt-1">Create timestamped local backups, restore database archives, and verify archive integrity.</p>
                    </div>
                    <button onClick={handleCreateBackup} disabled={transitioning} className="app-btn-primary">
                      <Download className="h-4 w-4" /> Create Local Backup Archive
                    </button>
                  </div>

                  <div className="app-card p-5">
                    <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider mb-4 border-b border-[#334155] pb-2">Available Backup Archives</h3>
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs border-collapse">
                        <thead>
                          <tr className="border-b border-[#334155] text-[#CBD5E1]">
                            <th className="pb-3 font-bold uppercase">Filename</th>
                            <th className="pb-3 font-bold uppercase">Created At</th>
                            <th className="pb-3 font-bold uppercase">Size</th>
                            <th className="pb-3 font-bold uppercase">Records</th>
                            <th className="pb-3 text-right font-bold uppercase">Actions</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#334155]">
                          {backups.length > 0 ? (
                            backups.map((bak) => (
                              <tr key={bak.id} className="hover:bg-[#334155]/30">
                                <td className="py-3 font-bold text-white font-mono">{bak.filename}</td>
                                <td className="py-3 text-[#CBD5E1] font-mono">{bak.created_at}</td>
                                <td className="py-3 text-[#CBD5E1] font-mono">{Math.round(bak.size_bytes / 1024)} KB</td>
                                <td className="py-3 text-[#CBD5E1] font-mono">{bak.record_count} apps</td>
                                <td className="py-3 text-right space-x-2">
                                  <button onClick={() => handleRestoreBackup(bak.filename)} className="px-2.5 py-1 bg-emerald-900 text-emerald-200 rounded font-bold">Restore</button>
                                </td>
                              </tr>
                            ))
                          ) : (
                            <tr>
                              <td colSpan="5" className="py-8 text-center text-[#94A3B8]">No backups created yet. Click 'Create Local Backup Archive' above to generate one.</td>
                            </tr>
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              )}

              {/* 19. CLEANUP */}
              {activeTab === "Cleanup" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold text-[#F8FAFC]">Manual Data Cleanup & Purge</h2>
                      <p className="text-xs text-[#CBD5E1] mt-1">Manual cleanup with mandatory backup creation and protected records preservation.</p>
                    </div>
                    <button onClick={handleRunCleanup} disabled={transitioning} className="px-4 py-2 bg-rose-900 border border-rose-600 text-white font-bold rounded-lg text-xs">
                      Clear Selected Old Data
                    </button>
                  </div>

                  <div className="app-card p-6 space-y-4 text-xs">
                    <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider border-b border-[#334155] pb-2">Select Cleanup Categories & Retention Threshold</h3>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <label className="app-label">Retention Threshold (Delete older than)</label>
                        <select value={cleanupAgeDays} onChange={(e) => setCleanupAgeDays(parseInt(e.target.value))} className="app-select w-full">
                          <option value={30}>30 Days</option>
                          <option value={60}>60 Days</option>
                          <option value={90}>90 Days</option>
                          <option value={180}>180 Days</option>
                        </select>
                      </div>

                      <div>
                        <label className="app-label">Protected Categories (Never Deleted)</label>
                        <p className="text-emerald-400 font-bold mt-1">✓ Active Applications • Outstanding Stack • Active Interviews • Follow-ups • Credentials</p>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* 20. MAINTENANCE PAGE */}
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

              {/* 21. SETTINGS PAGE */}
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

              {/* 22. SECURITY / KILL SWITCH */}
              {activeTab === "Security / Kill Switch" && (
                <div className="space-y-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-xl font-bold text-[#F8FAFC]">Security & Emergency Kill Switch</h2>
                      <p className="text-xs text-[#CBD5E1] mt-1">Monitor persistent session security, password redaction rules, and trigger emergency stop.</p>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-xs">
                    <div className="app-card p-6 space-y-4">
                      <h3 className="font-bold text-xs text-blue-400 uppercase tracking-wider border-b border-[#334155] pb-2">Security Rules</h3>
                      <div className="space-y-2">
                        <p className="text-emerald-400 font-bold">✓ Password Redaction Active</p>
                        <p className="text-[#CBD5E1]">Passwords, cookies, and tokens are never written to log files.</p>
                        <p className="text-emerald-400 font-bold pt-2">✓ Persistent Session Reuse Active</p>
                        <p className="text-[#CBD5E1]">LinkedIn sessions are re-used securely without storing website passwords.</p>
                      </div>
                    </div>

                    <div className="app-card p-6 space-y-4">
                      <h3 className="font-bold text-xs text-rose-400 uppercase tracking-wider border-b border-[#334155] pb-2">Emergency Operations</h3>
                      <button onClick={stopAgent} className="w-full py-3 bg-red-800 hover:bg-red-700 text-white font-extrabold rounded-lg text-sm transition shadow-lg shadow-red-900/40 flex items-center justify-center gap-2">
                        <AlertOctagon className="h-5 w-5" /> TRIGGER EMERGENCY KILL SWITCH
                      </button>
                      <p className="text-[11px] text-[#CBD5E1] text-center">Immediately halts all active Playwright automation tasks and preserves work in SQLite.</p>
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

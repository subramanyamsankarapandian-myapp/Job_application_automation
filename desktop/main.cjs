const { app, BrowserWindow } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const fs = require('fs');

let pythonProcess = null;

function createWindow() {
  const isProd = app.isPackaged;
  const iconPath = isProd
    ? path.join(process.resourcesPath, 'assets', 'icons', 'icon.ico')
    : path.join(__dirname, '..', 'assets', 'icons', 'icon.ico');

  const win = new BrowserWindow({
    width: 1300,
    height: 850,
    icon: iconPath,
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false
    },
    backgroundColor: '#030712',
    title: 'Antigravity Job Application Dashboard'
  });

  // Load from Vite dev server during development, or static dist build in production
  if (!isProd) {
    console.log("Loading React from local development URL: http://localhost:5173");
    win.loadURL('http://localhost:5173');
  } else {
    const indexPath = path.join(__dirname, 'dist', 'index.html');
    const exists = fs.existsSync(indexPath);
    console.log(`Loading React from: ${indexPath}`);
    console.log(`File Exists: ${exists}`);
    console.log(`Current __dirname: ${__dirname}`);
    console.log(`Current working directory: ${process.cwd()}`);
    win.loadFile(indexPath);
  }
  // Only open DevTools in development
  if (!isProd) {
    win.webContents.openDevTools();
  }

  win.webContents.on("did-fail-load", (...args) => {
    console.error("Failed to load React Dashboard layout!", args);
    if (!isProd) win.webContents.openDevTools();
  });
}

app.whenReady().then(() => {
  console.log('APP START');
  const isProd = app.isPackaged;

  // In production: use userData dir as the working directory so SQLite, logs,
  // browser profiles and generated resumes are stored in a WRITABLE location
  // (e.g. C:\Users\<user>\AppData\Roaming\antigravity-ai\) and survive updates.
  // In dev: use the source repo root as the working directory.
  let workDir;
  if (isProd) {
    workDir = app.getPath('userData');
    console.log(`Production workDir (userData): ${workDir}`);

    // Bootstrap: copy bundled storage files to userData on first launch
    const resourcesStorage = path.join(process.resourcesPath, 'storage');
    const userStorage = path.join(workDir, 'storage');
    const filesToCopy = [
      path.join('input', 'resume_data.json'),
      path.join('input', 'profile.json'),
      'config.json',
    ];

    for (const relPath of filesToCopy) {
      const src = path.join(resourcesStorage, relPath);
      const dest = path.join(userStorage, relPath);
      if (!fs.existsSync(dest) && fs.existsSync(src)) {
        fs.mkdirSync(path.dirname(dest), { recursive: true });
        fs.copyFileSync(src, dest);
        console.log(`Bootstrapped: ${relPath}`);
      }
    }

    // Ensure required writable directories exist
    for (const dir of [
      path.join(workDir, 'storage', 'input'),
      path.join(workDir, 'storage', 'output', 'generated_resumes'),
      path.join(workDir, 'storage', 'logs'),
      path.join(workDir, 'storage', 'browser_profile'),
    ]) {
      fs.mkdirSync(dir, { recursive: true });
    }
  } else {
    workDir = path.join(__dirname, '..');
    console.log(`Development workDir (repo root): ${workDir}`);
  }

  if (!isProd) {
    // Development mode: run dashboard.py via venv python
    const venvPython = process.platform === 'win32'
      ? path.join(workDir, 'venv', 'Scripts', 'python.exe')
      : path.join(workDir, 'venv', 'bin', 'python');

    const pythonBin = fs.existsSync(venvPython) ? venvPython : 'python';
    console.log(`Spawning Python backend dev script from: ${pythonBin}`);
    pythonProcess = spawn(pythonBin, [path.join(workDir, 'desktop', 'dashboard.py')], {
      cwd: workDir,
      stdio: 'inherit',
      windowsHide: true
    });
  } else {
    // Production mode: run compiled dashboard.exe from extraResources
    const exePath = path.join(process.resourcesPath, 'dashboard', 'dashboard.exe');
    if (fs.existsSync(exePath)) {
      console.log(`Spawning compiled Python binary from: ${exePath}`);
      pythonProcess = spawn(exePath, [], {
        cwd: workDir,         // CRITICAL: writable userData dir, not read-only resourcesPath
        stdio: 'inherit',
        windowsHide: true,
        env: {
          ...process.env,
          ANTIGRAVITY_WORKDIR: workDir,   // Let Python backend know the data root
        }
      });
    } else {
      console.error(`Compiled Python binary not found at: ${exePath}`);
    }
  }

  createWindow();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
    }
  });
});

app.on('window-all-closed', () => {
  if (pythonProcess) {
    console.log('Killing Python backend process...');
    pythonProcess.kill();
  }
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

const { app, BrowserWindow } = require('electron');
const path = require('path');
const { spawn } = require('child_process');

let pythonProcess = null;

function createWindow() {
  const win = new BrowserWindow({
    width: 1300,
    height: 850,
    icon: path.join(__dirname, '..', 'assets', 'icons', 'icon.ico'),
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false
    },
    backgroundColor: '#030712',
    title: 'Antigravity Job Application Dashboard'
  });

  // Load from Vite dev server during development, or static dist build in production
  const isDev = process.env.NODE_ENV === 'development';
  if (isDev) {
    win.loadURL('http://localhost:5173');
  } else {
    win.loadFile(path.join(__dirname, 'dist', 'index.html'));
  }
}

app.whenReady().then(() => {
  // Spawn Python backend process
  const rootDir = path.join(__dirname, '..');
  const isDev = process.env.NODE_ENV === 'development';
  
  if (isDev) {
    const venvPython = process.platform === 'win32' 
      ? path.join(rootDir, 'venv', 'Scripts', 'python.exe')
      : path.join(rootDir, 'venv', 'bin', 'python');
      
    const pythonBin = require('fs').existsSync(venvPython) ? venvPython : 'python';
    console.log(`Spawning Python backend dev script from: ${pythonBin}`);
    pythonProcess = spawn(pythonBin, [path.join(rootDir, 'desktop', 'dashboard.py')], {
      cwd: rootDir,
      stdio: 'inherit'
    });
  } else {
    // Production mode spawns the compiled binary directly
    const exePath = path.join(__dirname, 'dashboard', 'dashboard.exe');
    if (require('fs').existsSync(exePath)) {
      console.log(`Spawning compiled Python binary from: ${exePath}`);
      pythonProcess = spawn(exePath, [], {
        cwd: rootDir,
        stdio: 'inherit'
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

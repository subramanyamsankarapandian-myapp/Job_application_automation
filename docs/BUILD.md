# Antigravity AI - Build & Packaging System Documentation

This guide describes the clean production build and packaging architecture for the Antigravity AI desktop application container.

---

## 1. Directory & Build Structure

The workspace is organized to isolate source code, compile targets, and final installer resources:

* **`desktop/`**: React frontend workspace (Vite compiler, Tailwind CSS configs) and Electron main controller.
  * **`dist/`**: Vite compilation destination for React static pages.
  * **`main.cjs`**: Electron application shell process manager.
  * **`package.json`**: Electron metadata configurations.
  * **`electron-builder.json`**: Electron Builder NSIS installer profiles.
* **`build/`**: Target directory for PyInstaller compilation objects.
  * **`dashboard/`**: Packaged self-contained Python dashboard server (`dashboard.exe` and native libraries).
  * **`work/`**: Isolated PyInstaller intermediate compilation objects.
* **`dist-release/build/`**: Directory where final installer files reside.
  * **`Antigravity AI Setup 1.0.0.exe`**: Completed Windows executable installer wizard.
  * **`win-unpacked/`**: Portable compiled app workspace.
* **`assets/`**: Visual resources (multi-size `.ico` app frame icon, tray PNG files, welcome screenshots).

---

## 2. Development Workflow

To run and debug the app inside a development sandbox:

1. **Activate Python Virtual Environment**:
   ```powershell
   .\venv\Scripts\activate
   ```
2. **Start Python Dashboard Server**:
   ```powershell
   python desktop/dashboard.py
   ```
3. **Launch Vite Development Server**:
   ```powershell
   cd desktop
   npm run dev
   ```
4. **Launch Electron Shell Container** (in a separate terminal inside `desktop/`):
   Set Node development environment settings and run Electron:
   ```powershell
   $env:NODE_ENV="development"
   npm start
   ```

---

## 3. Production Release Packaging Workflow

The release compilation is structured as a robust 3-stage sequence:

### Step 1: Pre-Build Compilation
Run the asset preparer script to compile the frontend Vite package and compile the Python server binary:
```powershell
python scripts/build_installer.py
```
This script:
1. Runs `npm run build` inside `desktop/` to generate production web static views inside `desktop/dist/`.
2. Runs PyInstaller with correct search path mapping to compile `desktop/dashboard.py` into `build/dashboard/dashboard.exe`.

### Step 2: Packaging Executables
Inside the `desktop/` directory, invoke Electron Builder:
```powershell
cd desktop
npm run dist
```
This packages the files specified in `electron-builder.json` into a single setup installer under `dist-release/build/Antigravity AI Setup 1.0.0.exe`.

---

## 4. Troubleshooting & Best Practices

* **Icon Size Error**: Electron Builder requires the first frame of the `.ico` file to be at least `256x256` pixels. Do not put `16x16` or `32x32` frames as the first element in the ICO generation array.
* **Python Module Errors**: If the compiled `dashboard.exe` reports missing packages at runtime, ensure all import paths (`shared`, `engine`, `database`) are explicitly passed via `--paths` to the PyInstaller execution block in `scripts/build_installer.py`.
* **Path Mappings**: Standard Electron builds compile assets inside a read-only ASAR archive. Always copy Python binaries and icon resources outside the ASAR using the `extraResources` configuration, and resolve runtime paths using `process.resourcesPath` inside Electron code.

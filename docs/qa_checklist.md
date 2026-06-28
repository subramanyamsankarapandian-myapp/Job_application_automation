# Manual QA Validation Checklist - Antigravity AI v1.0

This manual QA verification guide details test procedures, expected logs, and validation behaviors to certify the job automation desktop container.

---

## 1. Application Launch & Startup Verification
1. **Action**: Run `launch_dashboard.bat` (or execute `npm start` inside the distribution folder).
2. **Checks**:
   * Verify the loading splash screen displays correctly.
   * Verify the Electron container window renders at `1300x850` pixels.
   * Verify the custom levitation branding icon is shown on the window header and OS taskbar.
   * Verify standard output log stream displays: `Spawning Python backend from: ...`

---

## 2. Profile Selection & Limits
1. **Action**: Select the **Profiles** view in the sidebar.
2. **Checks**:
   * Verify the form input values display the active candidate profile.
   * Modify the **Daily Submissions Limit** value and press **Save**.
   * Open SQLite database via tool/CLI and verify `profile_metrics` table registers daily quotas:
     ```sql
     SELECT * FROM profile_metrics WHERE date = DATE('now', 'localtime');
     ```

---

## 3. Playwright Browser Isolation
1. **Action**: Press **Resume Agent** on the bottom status panel.
2. **Checks**:
   * Verify Playwright opens Edge in CDP debugging mode.
   * Inspect directory `storage/edge-profile-default/` to ensure isolated cookies, logins, and session storage remain separate.
   * Verify that closing the browser triggers a recovery warning in `storage/logs/app.log`:
     `Target page is closed or invalid. Attempting to recover...`

---

## 4. Submissions & Form Question Answering
1. **Action**: Trigger a test application run over Lever/Greenhouse.
2. **Checks**:
   * Verify the State Machine transitions sequentially:
     `DISCOVERED` → `OPENED` → `RESUME_GENERATED` → `RESUME_UPLOADED`
   * If a combobox dropdown or custom field is encountered:
     * Verify the console outputs: `ALERT: User input required for field...`
     * Verify the modal panel displays a 60s input prompt.
     * Fill the field, and verify that the automation resumes cleanly.

---

## 5. System Maintenance & Cleanup
1. **Action**: Select the **Maintenance** view in the sidebar, and press **Clean Cached Resumes**.
2. **Checks**:
   * Verify temporary PDF and DOCX files older than 7 days inside `storage/temp/` are deleted.
   * Verify the console log returns: `Cleaned up ... temporary files successfully.`

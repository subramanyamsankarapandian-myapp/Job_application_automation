# 11 UI Design System - Job Acquisition Platform v2.0

## 1. Aesthetic Design Language
The dashboard utilizes a premium **Glassmorphism** visual theme. The interface relies on semi-transparent containers, multi-layered card shadows, backdrop blurs, and HSL (Hue, Saturation, Lightness) color variables to create a modern, sleek workspace dashboard that responds gracefully to various screen dimensions.

```text
+--------------------------------------------------------+
|  [Logo] Platform Control         Status: [ Active ]    |
+--------------------------------------------------------+
|  +-------------------+  +---------------------------+  |
|  |   Pending Card    |  |       Analytics Card      |  |
|  |  (Backdrop Blur)  |  |  (HSL Gradients / Charts) |  |
|  +-------------------+  +---------------------------+  |
|  +--------------------------------------------------+  |
|  |                Applications Table                |  |
|  +--------------------------------------------------+  |
+--------------------------------------------------------+
```

---

## 2. Design Tokens

### 2.1 HSL Color Palette
Rather than static hex values, the dashboard defines semantic HSL variables supporting easy theme adjustments:
* `--bg-primary`: `hsl(224, 25%, 12%)` (Deep dark slate background)
* `--bg-card`: `hsla(224, 20%, 20%, 0.45)` (Semi-transparent dark glass container)
* `--border-glass`: `hsla(0, 0%, 100%, 0.08)` (Subtle white translucent border)
* `--text-primary`: `hsl(210, 20%, 98%)` (High-contrast bright off-white)
* `--text-secondary`: `hsl(215, 15%, 75%)` (Muted slate blue text)
* `--accent-cyan`: `hsl(180, 100%, 48%)` (Cyan glow highlight)
* `--accent-emerald`: `hsl(145, 80%, 45%)` (Green success status indicator)
* `--accent-coral`: `hsl(0, 85%, 60%)` (Red/Coral error status indicator)

### 2.2 Typography
* **Font-Family**: `'Outfit', 'Inter', system-ui, sans-serif` (Imported from Google Fonts API).
* **Weights**: `300` (Light), `400` (Regular), `600` (Semi-bold), `800` (Extra-bold).

---

## 3. Layout Grid & Glassmorphic Rules

### 3.1 Transparent Blur Container Styles:
To achieve the glassmorphic design system:
```css
.glass-panel {
    background: var(--bg-card);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid var(--border-glass);
    box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
    border-radius: 16px;
}
```

### 3.2 Responsive Grid Architecture:
The layout separates information into logical areas:
* **Header Bar**: Displays application name and real-time agent execution status toggle (e.g. Active, Idle, Paused).
* **Stats Section**: A 4-column responsive grid layout:
  * Total Applications
  * Successful Applications
  * Pending Approvals
  * Failed / Skips
* **Interactive Approvals Panel**: Center-stage panel presenting the active job card waiting in `REVIEW_MODE`. Features actionable glass button elements ("Approve" in green glow, "Skip" in transparent white, "Reject" in red glow).
* **Historical Activity Table**: List panel depicting previous application records with status-specific colored badges.

---

## 4. Micro-animations & Interactive Behaviors
* **Hover Expansion**: Glass panels scale up slightly (`transform: translateY(-2px)`) with smooth CSS transitions (`transition: transform 0.2s ease`).
* **Active Badge Pulse**: Status indicators (like the green pulse on active agent runs) use CSS keyframe animations:
  ```css
  @keyframes pulse {
      0% { box-shadow: 0 0 0 0 rgba(0, 240, 240, 0.4); }
      70% { box-shadow: 0 0 0 10px rgba(0, 240, 240, 0); }
      100% { box-shadow: 0 0 0 0 rgba(0, 240, 240, 0); }
  }
  ```
* **Button Glow**: Action buttons feature radial drop shadows matching their semantic color codes on mouseover.

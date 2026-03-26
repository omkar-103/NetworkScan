# Network Port Scanner GUI

<p align="center">
  <img src="screenshot.png" alt="PORTSCAN // ZERO UI" width="700">
</p>

A high-performance, visually stunning multi-threaded TCP port scanner with a retro-futuristic hacker aesthetic. Built for speed and visual clarity.

## ✨ Features

- **⚡ Multi-Threaded Scanning** – Up to 500+ concurrent workers for lightning-fast port checks.
- **🌀 Real-Time Radar** – Animate radar sweep visualization with glowing "hits" on discovered open ports.
- **📟 Terminal Interface Tuning** – Slick scrolling terminal with colored tags (`[OPEN]`) and boot sequence animation.
- **📊 Live Statistics** – Track progress with detailed metrics:
  - **Scanned Count**
  - **Open Ports**
  - **Elapsed Time**
  - **Scanning Speed (Ports/s)**
- **📁 Service Mapping** – Automatically identifies 20+ common services (HTTP, SSH, FTP, MySQL, RDP, etc.).
- **💾 Result Export** – Export your findings to a cleanly formatted `.txt` report.
- **🎨 Modern Aesthetic** – Deep-space dark theme with high-contrast accent colors (Cyan, Emerald, Crimson).

## 🛠️ Requirements

- **Python 3.7+**
- **Tkinter** (usually comes with Python)
- No third-party dependencies – pure standard library power.

## 🚀 Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/techtrainer20/nmap_portscan_gui.git
   cd nmap_portscan_gui
   ```

2. **Run the script:**
   ```bash
   python portscanergui.py
   ```

## 🎮 How to Use

1. **Enter Host:** Provide a target IP address (e.g., `192.168.1.1`) or hostname (e.g., `scanme.nmap.org`).
2. **Set Range:** Define the start and end ports (defaults: `1` to `1024`).
3. **Launch Scan:** Click **▶ SCAN** to start. Watch the radar and terminal pulse to life.
4. **Monitor:** Use the statistics panel to track performance in real-time.
5. **Stop/Save:** Halt the scan at any point with **■ STOP** and export results with **EXPORT .TXT**.

## 🛑 Disclaimer

This tool is intended for educational and authorized network security testing only. Scanning networks without permission is illegal. Use responsibly.

## 📄 License

This project is licensed under the [MIT License](https://opensource.org/licenses/MIT).

---

<p align="center">
  created / modified by <a href="http://omkarparelkar.com">omkar parelkar</a>
</p>

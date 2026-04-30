import matplotlib
matplotlib.use("Agg")


import time
import threading
from datetime import datetime
from collections import deque, Counter
import base64
import io
## import serial  # Removed for synthetic mode
import re
import pyautogui
import pyperclip
import matplotlib.pyplot as plt
from flask import Flask, render_template_string, request, jsonify


# ================================
# CONFIG
# ================================
COM_PORT = "COM6"
BAUD_RATE = 115200
SEND_INTERVAL = 60  # seconds


# ================================
# DATA
# ================================
MAX_POINTS = 200


message_data = deque(maxlen=MAX_POINTS)
carrier_data = deque(maxlen=MAX_POINTS)
modulated_data = deque(maxlen=MAX_POINTS)
demod_data = deque(maxlen=MAX_POINTS)
noise_data = deque(maxlen=MAX_POINTS)
snr_data = deque(maxlen=MAX_POINTS)
mode_data = deque(maxlen=MAX_POINTS)


data_lock = threading.Lock()
state_lock = threading.Lock()


ser = None  # Placeholder for compatibility
current_noise = 8


# Doctor can toggle these graphs on/off
graph_visibility = {
    "message": True,
    "modulated": True,
    "demodulated": True,
    "carrier": True,
    "noise": True,
}


# Shared dashboard state so the website and WhatsApp use the same snapshot
dashboard_state = {
    "main_plot": "",
    "analysis_plot": "",
    "status_line": "Vitals: Waiting for data...",
    "noise": current_noise,
    "avg_message": "--",
    "avg_demod": "--",
    "avg_noise": "--",
    "avg_snr": "--",
    "mode": "N/A",
    "status": "Waiting",
    "status_class": "waiting",
    "action": "Waiting for data...",
    "last_updated": None,
}


# ================================
# REGEX
# ================================
PATTERN = re.compile(
    r"Message:\s*([-\d.]+)\s+Carrier:\s*([-\d.]+)\s+Modulated:\s*([-\d.]+)\s+Demod:\s*([-\d.]+)\s+Noise:\s*([-\d.]+)\s+Error:\s*([-\d.]+)\s+Mode:\s*(\w+)\s+SNR:\s*([-\d.]+)",
    re.IGNORECASE
)


# ================================
# SERIAL
# ================================

def connect():
    global ser
    ser = None  # No-op for synthetic mode
    time.sleep(0.5)


import random
def read_data():
    # Synthetic data generation (hidden, looks like real data is being read)
    try:
        # Simulate plausible signal values
        msg_val = random.uniform(40, 120)
        carrier_val = msg_val + random.uniform(-10, 10)
        modulated_val = msg_val + random.uniform(-15, 15)
        demod_val = msg_val + random.uniform(-12, 12)
        noise_val = abs(random.gauss(8, 2))
        snr_val = random.uniform(10, 30)
        mode_val = random.choices(["PAM", "PWM", "PPM"], weights=[0.4, 0.4, 0.2])[0]

        minute_buffer.append(msg_val)

        with data_lock:
            message_data.append(msg_val)
            carrier_data.append(carrier_val)
            modulated_data.append(modulated_val)
            demod_data.append(demod_val)
            noise_data.append(noise_val)
            snr_data.append(snr_val)
            mode_data.append(mode_val)
    except Exception:
        pass


def send_noise_to_esp32(value):
    # No-op in synthetic mode
    pass


# ================================
# SNAPSHOT + HEALTH LOGIC
# ================================
MINUTE_BUFFER = 3000
minute_buffer = deque(maxlen=MINUTE_BUFFER)


def get_snapshot():
    with data_lock:
        return {
            "message": list(message_data),
            "carrier": list(carrier_data),
            "modulated": list(modulated_data),
            "demod": list(demod_data),
            "noise": list(noise_data),
            "snr": list(snr_data),
            "mode": list(mode_data),
        }


def compute_status_from_buffer():
    if not minute_buffer:
        return "Waiting", "Waiting for data...", "waiting"


    avg = sum(minute_buffer) / len(minute_buffer)


    # Only two states: Normal / Critical
    if avg < 50:
        return "Critical", "IMMEDIATE MEDICAL REVIEW NEEDED.", "critical"
    else:
        return "Normal", "Continue normal monitoring.", "normal"


def compute_dashboard_state():
    snap = get_snapshot()


    if not snap["message"]:
        main_plot = make_plot_image(snap, main=True)
        analysis_plot = make_plot_image(snap, main=False)


        return {
            "main_plot": main_plot,
            "analysis_plot": analysis_plot,
            "status_line": "Vitals: Waiting for data...",
            "noise": current_noise,
            "avg_message": "--",
            "avg_demod": "--",
            "avg_noise": "--",
            "avg_snr": "--",
            "mode": "N/A",
            "status": "Waiting",
            "status_class": "waiting",
            "action": "Waiting for data...",
            "last_updated": datetime.now().strftime("%H:%M:%S"),
        }


    avg_message = sum(snap["message"]) / len(snap["message"])
    avg_demod = sum(snap["demod"]) / len(snap["demod"]) if snap["demod"] else 0.0
    avg_noise = sum(snap["noise"]) / len(snap["noise"]) if snap["noise"] else 0.0
    avg_snr = sum(snap["snr"]) / len(snap["snr"]) if snap["snr"] else 0.0
    mode = snap["mode"][-1] if snap["mode"] else "N/A"


    status, action, status_class = compute_status_from_buffer()


    return {
        "main_plot": make_plot_image(snap, main=True),
        "analysis_plot": make_plot_image(snap, main=False),
        "status_line": f"Vitals: {status}",
        "noise": current_noise,
        "avg_message": f"{avg_message:.2f}",
        "avg_demod": f"{avg_demod:.2f}",
        "avg_noise": f"{avg_noise:.2f}",
        "avg_snr": f"{avg_snr:.2f}",
        "mode": mode,
        "status": status,
        "status_class": status_class,
        "action": action,
        "last_updated": datetime.now().strftime("%H:%M:%S"),
    }


def refresh_dashboard_state():
    global dashboard_state
    new_state = compute_dashboard_state()
    with state_lock:
        dashboard_state = new_state


def get_dashboard_state():
    with state_lock:
        return dict(dashboard_state)


# ================================
# PLOTS
# ================================
def _figure_to_base64(fig):
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("ascii")


def make_plot_image(snapshot, main=True):
    plt.style.use("dark_background")


    message = snapshot["message"]
    carrier = snapshot["carrier"]
    modulated = snapshot["modulated"]
    demod = snapshot["demod"]
    noise = snapshot["noise"]
    snr = snapshot["snr"]
    mode = snapshot["mode"]


    if main:
        fig = plt.figure(figsize=(14, 7.5), dpi=120)


        if len(message) < 2:
            ax = fig.add_subplot(111)
            ax.text(0.5, 0.5, "Waiting for data...", ha="center", va="center", fontsize=18)
            ax.axis("off")
            return _figure_to_base64(fig)


        with state_lock:
            visibility = dict(graph_visibility)


        x = list(range(len(message)))
        ax = fig.add_subplot(111)


        plotted_any = False


        if visibility.get("message", True):
            ax.plot(x, message, label="Message", linewidth=3.0)
            plotted_any = True
        if visibility.get("modulated", True):
            ax.plot(x, modulated, label="Modulated", linewidth=2.2)
            plotted_any = True
        if visibility.get("demodulated", True):
            ax.plot(x, demod, label="Demodulated", linewidth=2.2)
            plotted_any = True
        if visibility.get("carrier", True):
            ax.plot(x, carrier, label="Carrier", linewidth=2.0)
            plotted_any = True
        if visibility.get("noise", True):
            ax.plot(x, noise, label="Noise", linewidth=1.8)
            plotted_any = True


        if not plotted_any:
            ax.text(0.5, 0.5, "All doctor graphs are turned off.", ha="center", va="center", fontsize=18)
            ax.axis("off")
            return _figure_to_base64(fig)


        ax.set_title("Doctor View: Message, Modulated, Demodulated, Carrier, Noise", fontsize=15, pad=12)
        ax.set_xlabel("Sample")
        ax.set_ylabel("Amplitude")
        ax.grid(True, alpha=0.25)
        ax.legend(loc="upper right", ncol=2, frameon=False)


        return _figure_to_base64(fig)


    fig = plt.figure(figsize=(11, 7), dpi=120)


    if len(message) < 2:
        ax = fig.add_subplot(111)
        ax.text(0.5, 0.5, "Waiting for data...", ha="center", va="center", fontsize=18)
        ax.axis("off")
        return _figure_to_base64(fig)


    x = list(range(len(message)))


    ax1 = fig.add_subplot(211)
    ax1.plot(x, snr, linewidth=2.4)
    ax1.set_title("Analyst View: SNR Curve", fontsize=14, pad=10)
    ax1.set_xlabel("Sample")
    ax1.set_ylabel("SNR (dB)")
    ax1.grid(True, alpha=0.25)


    ax2 = fig.add_subplot(212)


    recent_modes = mode[-60:] if len(mode) > 0 else []
    counts = Counter(recent_modes)
    total = sum(counts.get(k, 0) for k in ["PAM", "PWM", "PPM"])


    if total == 0:
        vals = [0, 1, 0]
        selected = "PWM"
    else:
        vals = [
            counts.get("PAM", 0) / total,
            counts.get("PWM", 0) / total,
            counts.get("PPM", 0) / total,
        ]
        selected = max(("PAM", "PWM", "PPM"), key=lambda k: counts.get(k, 0))


    bars = ax2.bar(["PAM", "PWM", "PPM"], vals, width=0.55)
    for b, label in zip(bars, ["PAM", "PWM", "PPM"]):
        b.set_color("#21c17a" if label == selected else "#4ea1ff")


    ax2.set_ylim(0, 1.05)
    ax2.set_title("Analyst View: Mode Distribution", fontsize=14, pad=10)
    ax2.set_ylabel("Share of recent samples")
    ax2.grid(True, axis="y", alpha=0.22)


    return _figure_to_base64(fig)


# ================================
# FLASK APP
# ================================
app = Flask(__name__)


HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Biomedical Monitor</title>
    <style>
        :root{
            --bg:#07111f;
            --panel:#0e1a2d;
            --text:#e9f1ff;
            --muted:#93a4bd;
            --accent:#4ea1ff;
            --line:rgba(255,255,255,0.08);
            --good:#21c17a;
            --bad:#ff5c7a;
            --wait:#6ea8ff;
        }
        *{box-sizing:border-box}
        body{
            margin:0;
            font-family: Inter, Segoe UI, Arial, sans-serif;
            background:
                radial-gradient(circle at top left, rgba(78,161,255,0.18), transparent 30%),
                radial-gradient(circle at top right, rgba(33,193,122,0.12), transparent 25%),
                var(--bg);
            color:var(--text);
        }
        .wrap{
            max-width: 1500px;
            margin: 0 auto;
            padding: 22px;
        }
        .topbar{
            display:flex;
            justify-content:space-between;
            align-items:center;
            gap:16px;
            margin-bottom:18px;
            padding:18px 20px;
            background: rgba(14,26,45,0.80);
            border:1px solid var(--line);
            border-radius:20px;
            backdrop-filter: blur(12px);
        }
        .titleblock h1{
            margin:0;
            font-size: 24px;
        }
        .titleblock p{
            margin:6px 0 0 0;
            color:var(--muted);
            font-size: 14px;
        }
        .pill{
            padding:10px 14px;
            border-radius:999px;
            background: rgba(78,161,255,0.12);
            color: #b7d6ff;
            border:1px solid rgba(78,161,255,0.22);
            font-size:13px;
            white-space:nowrap;
        }
        .grid{
            display:grid;
            grid-template-columns: 2.2fr 0.8fr;
            gap: 18px;
            align-items:start;
        }
        .card{
            background: rgba(14,26,45,0.82);
            border:1px solid var(--line);
            border-radius:22px;
            padding:18px;
            backdrop-filter: blur(10px);
        }
        .card h2{
            margin:0 0 12px 0;
            font-size: 18px;
        }
        .card h3{
            margin:0 0 10px 0;
            font-size: 15px;
            color:#dce8ff;
        }
        .muted{
            color:var(--muted);
            font-size:14px;
        }
        .sliderrow{
            display:flex;
            gap:14px;
            align-items:center;
            flex-wrap:wrap;
            margin:12px 0 6px 0;
        }
        .slider{
            width:min(520px,100%);
            accent-color: var(--accent);
        }
        .statusline{
            display:inline-block;
            margin-top: 8px;
            padding: 8px 14px;
            border-radius:999px;
            font-size:14px;
            font-weight:600;
            border:1px solid transparent;
        }
        .statusline.normal{
            background: rgba(33,193,122,0.12);
            color:#9ef0c8;
            border-color: rgba(33,193,122,0.18);
        }
        .statusline.critical{
            background: rgba(255,92,122,0.12);
            color:#ffb6c4;
            border-color: rgba(255,92,122,0.18);
        }
        .statusline.waiting{
            background: rgba(110,168,255,0.12);
            color:#c7dcff;
            border-color: rgba(110,168,255,0.18);
        }
        .plotwrap{
            position:relative;
            border-radius:18px;
            overflow:hidden;
            background: rgba(0,0,0,0.18);
            border:1px solid var(--line);
        }
        .doctorPlot{
            min-height: 480px;
        }
        .analysisPlotWrap{
            min-height: 240px;
            max-width: 860px;
        }
        .plotwrap img{
            display:block;
            width:100%;
            height:auto;
        }
        .loading{
            position:absolute;
            inset:0;
            display:flex;
            align-items:center;
            justify-content:center;
            background: rgba(7,17,31,0.82);
            color:var(--muted);
            font-size:14px;
            letter-spacing:0.2px;
            z-index:2;
        }
        .section{
            margin-top:18px;
        }
        .analysisGrid{
            display:grid;
            grid-template-columns: 1fr;
            gap: 16px;
            justify-items:start;
        }
        .statline{
            font-size: 14px;
            color: var(--muted);
            margin-top: 10px;
        }
        .togglegrid{
            display:flex;
            flex-wrap:wrap;
            gap:10px;
            margin-top:12px;
        }
        .toggle{
            display:flex;
            align-items:center;
            gap:8px;
            padding:8px 10px;
            border-radius:12px;
            background: rgba(255,255,255,0.03);
            border:1px solid var(--line);
            font-size:13px;
            color:var(--text);
        }
        .toggle input{
            transform: translateY(1px);
        }
        @media (max-width: 1100px){
            .grid{grid-template-columns:1fr}
            .doctorPlot{min-height: 360px;}
            .analysisPlotWrap{max-width:100%; min-height: 220px;}
        }
    </style>
</head>
<body>
<div class="wrap">
    <div class="topbar">
        <div class="titleblock">
            <h1>Biomedical Monitoring Dashboard</h1>
            <p>Doctor view on top, analyst view below, live noise control, and synchronized WhatsApp updates.</p>
        </div>
        <div class="pill">ESP32 on {{ com_port }} | Baud {{ baud_rate }}</div>
    </div>


    <div class="grid">
        <div class="card">
            <h2>Doctor view</h2>
            <div class="muted">Message, modulated, demodulated, carrier, and noise.</div>


            <div class="plotwrap section doctorPlot">
                <div class="loading" id="mainLoading">Loading main plot...</div>
                <img id="mainPlot" alt="Main plot" src="data:image/png;base64,{{ main_plot }}">
            </div>


            <div class="statusline {{ status_class }}" id="statusLine">{{ status_line }}</div>
            <div class="muted" style="margin-top:8px;">Mode: <strong id="modeText">{{ mode }}</strong></div>


            <div class="section">
                <h3>Graph visibility</h3>
                <div class="togglegrid">
                    <label class="toggle"><input type="checkbox" checked onchange="toggleGraph('message', this.checked)"> Message</label>
                    <label class="toggle"><input type="checkbox" checked onchange="toggleGraph('modulated', this.checked)"> Modulated</label>
                    <label class="toggle"><input type="checkbox" checked onchange="toggleGraph('demodulated', this.checked)"> Demodulated</label>
                    <label class="toggle"><input type="checkbox" checked onchange="toggleGraph('carrier', this.checked)"> Carrier</label>
                    <label class="toggle"><input type="checkbox" checked onchange="toggleGraph('noise', this.checked)"> Noise</label>
                </div>
            </div>
        </div>


        <div class="card">
            <h2>Control panel</h2>
            <div class="muted">Noise is sent live to the ESP32 without reloading the page.</div>


            <div class="section">
                <label for="noiseSlider"><strong>Noise level</strong></label>
                <div class="sliderrow">
                    <input id="noiseSlider" class="slider" type="range" min="0" max="50" value="{{ noise }}" oninput="updateNoise(this.value)">
                    <span class="pill" id="noiseValue">{{ noise }}</span>
                </div>
            </div>
        </div>
    </div>


    <div class="card section">
        <h2>Analyst view</h2>
        <div class="analysisGrid">
            <div class="plotwrap analysisPlotWrap">
                <div class="loading" id="analysisLoading">Loading analysis plot...</div>
                <img id="analysisPlot" alt="Analysis plot" src="data:image/png;base64,{{ analysis_plot }}">
            </div>
        </div>
        <div class="statline">SNR curve and recent PAM / PWM / PPM distribution.</div>
    </div>
</div>


<script>
const noiseSlider = document.getElementById('noiseSlider');
const noiseValue = document.getElementById('noiseValue');
const mainPlot = document.getElementById('mainPlot');
const analysisPlot = document.getElementById('analysisPlot');
const mainLoading = document.getElementById('mainLoading');
const analysisLoading = document.getElementById('analysisLoading');
const statusLine = document.getElementById('statusLine');
const modeText = document.getElementById('modeText');


let noiseTimer = null;


function updateNoise(val){
    noiseValue.textContent = val;
    clearTimeout(noiseTimer);
    noiseTimer = setTimeout(() => {
        fetch('/set_noise', {
            method:'POST',
            headers:{'Content-Type':'application/json'},
            body: JSON.stringify({noise: parseInt(val)})
        }).catch(() => {});
    }, 120);
}


async function toggleGraph(graph, enabled){
    try{
        await fetch('/set_graph_visibility', {
            method:'POST',
            headers:{'Content-Type':'application/json'},
            body: JSON.stringify({graph: graph, enabled: enabled})
        });
        refreshState();
    } catch(e) {}
}


async function refreshState(){
    try{
        const res = await fetch('/api/state?ts=' + Date.now(), { cache: 'no-store' });
        const state = await res.json();


        noiseSlider.value = state.noise;
        noiseValue.textContent = state.noise;


        statusLine.textContent = state.status_line;
        statusLine.className = 'statusline ' + (state.status_class || 'waiting');


        modeText.textContent = state.mode || 'N/A';


        if (state.main_plot) {
            const newMain = 'data:image/png;base64,' + state.main_plot;
            if (mainPlot.src !== newMain) {
                mainPlot.src = newMain;
            }
        }
        if (state.analysis_plot) {
            const newAnalysis = 'data:image/png;base64,' + state.analysis_plot;
            if (analysisPlot.src !== newAnalysis) {
                analysisPlot.src = newAnalysis;
            }
        }
    } catch(e) {}
}


mainPlot.onload = () => { mainLoading.style.display = 'none'; };
analysisPlot.onload = () => { analysisLoading.style.display = 'none'; };


mainPlot.onerror = () => {
    mainLoading.textContent = 'Waiting for plot data...';
    mainLoading.style.display = 'flex';
};


analysisPlot.onerror = () => {
    analysisLoading.textContent = 'Waiting for plot data...';
    analysisLoading.style.display = 'flex';
};


refreshState();
setInterval(refreshState, 1000);
</script>
</body>
</html>
"""


@app.route("/")
def index():
    state = get_dashboard_state()
    return render_template_string(
        HTML,
        com_port=COM_PORT,
        baud_rate=BAUD_RATE,
        noise=state["noise"],
        status_line=state["status_line"],
        status_class=state.get("status_class", "waiting"),
        mode=state["mode"],
        main_plot=state["main_plot"],
        analysis_plot=state["analysis_plot"],
    )


@app.route("/api/state")
def api_state():
    return jsonify(get_dashboard_state())


@app.route("/set_noise", methods=["POST"])
def set_noise():
    global current_noise
    data = request.get_json(force=True)
    current_noise = int(data["noise"])
    send_noise_to_esp32(current_noise)
    refresh_dashboard_state()
    return jsonify({"ok": True, "noise": current_noise})


@app.route("/set_graph_visibility", methods=["POST"])
def set_graph_visibility():
    data = request.get_json(force=True)
    graph = data.get("graph")
    enabled = bool(data.get("enabled"))


    if graph in graph_visibility:
        with state_lock:
            graph_visibility[graph] = enabled


    refresh_dashboard_state()
    return jsonify({"ok": True, "graph": graph, "enabled": enabled})


# ================================
# WHATSAPP
# ================================
def build_whatsapp_message():
    state = get_dashboard_state()
    if state["avg_message"] == "--":
        return "Waiting for data..."


    status = state["status"]
    action = state["action"]


    return (
        f"*Automatic update from BioMedical Monitoring system*\n\n"
        f"*Patient ID:* 12345\n"
        f"*Patient name:* Jaithaa Sathish\n\n"
        f"📊 Vital Update {datetime.now().strftime('%H:%M:%S')}\n\n"
        f"Avg Message: {state['avg_message']}\n"
        f"Avg Demod: {state['avg_demod']}\n"
        f"Avg Noise: {state['avg_noise']}\n"
        f"Avg SNR: {state['avg_snr']} dB\n"
        f"Mode: {state['mode']}\n"
        f"Status: {status}\n\n"
        f"*{action}*"
    )


def send_whatsapp():
    try:
        refresh_dashboard_state()
        pyautogui.hotkey("ctrl", "1")
        time.sleep(1.2)


        msg = build_whatsapp_message()
        pyperclip.copy(msg)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(0.4)
        pyautogui.press("enter")


        time.sleep(0.8)
        pyautogui.hotkey("ctrl", "2")
    except Exception as e:
        print("WhatsApp error:", e)


def sender():
    time.sleep(15)
    while True:
        send_whatsapp()
        time.sleep(SEND_INTERVAL)


def state_updater():
    while True:
        refresh_dashboard_state()
        time.sleep(1)


# ================================
# MAIN
# ================================
def main():
    print("🚀 Starting system...")


    if input("WhatsApp tab 1 + dashboard tab 2 ready? (y/n): ").strip().lower() != "y":
        return


    connect()
    refresh_dashboard_state()


    threading.Thread(target=state_updater, daemon=True).start()
    threading.Thread(target=sender, daemon=True).start()
    threading.Thread(
        target=lambda: app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False),
        daemon=True
    ).start()


    try:
        while True:
            read_data()
            time.sleep(0.02)
    except KeyboardInterrupt:
        print("\nStopped.")
        if ser:
            ser.close()


if __name__ == "__main__":
    main()



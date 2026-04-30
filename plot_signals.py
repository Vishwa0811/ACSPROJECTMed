import matplotlib
matplotlib.use('Agg')  # 🔥 FIX TKINTER ISSUE

import time
import threading
from datetime import datetime
from collections import deque
import serial
import re
import pyautogui
import pyperclip
from flask import Flask, render_template_string, request
import matplotlib.pyplot as plt
import io
import base64

# ================================
# CONFIG
# ================================
COM_PORT = 'COM6'
BAUD_RATE = 115200
SEND_INTERVAL = 60

# ================================
# DATA BUFFERS
# ================================
max_points = 200
message_data = deque(maxlen=max_points)
carrier_data = deque(maxlen=max_points)
modulated_data = deque(maxlen=max_points)
demod_data = deque(maxlen=max_points)
noise_data = deque(maxlen=max_points)
error_data = deque(maxlen=max_points)
snr_data = deque(maxlen=max_points)
mode_data = deque(maxlen=max_points)

ser = None

# ================================
# REGEX (MATCHES ESP32 EXACTLY)
# ================================
PATTERN = re.compile(
    r'Message:\s*([-\d.]+)\s+Carrier:\s*([-\d.]+)\s+Modulated:\s*([-\d.]+)\s+Demod:\s*([-\d.]+)\s+Noise:\s*([-\d.]+)\s+Error:\s*([-\d.]+)\s+Mode:\s*(\w+)\s+SNR:\s*([-\d.]+)',
    re.IGNORECASE
)

# ================================
# SERIAL
# ================================
def connect():
    global ser
    ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)

def read_data():
    if ser and ser.in_waiting:
        try:
            line = ser.readline().decode(errors='ignore').strip()
            m = PATTERN.search(line)
            if m:
                message_data.append(float(m.group(1)))
                carrier_data.append(float(m.group(2)))
                modulated_data.append(float(m.group(3)))
                demod_data.append(float(m.group(4)))
                noise_data.append(float(m.group(5)))
                error_data.append(float(m.group(6)))
                mode_data.append(m.group(7))
                snr_data.append(float(m.group(8)))
        except:
            pass

# ================================
# FLASK
# ================================
app = Flask(__name__)

HTML = """
<html>
<head>
<meta http-equiv="refresh" content="1">
<style>
body { background:black; color:white; text-align:center; }
.slider { width: 300px; }
</style>
</head>
<body>

<h2>🏥 Biomedical Live Dashboard</h2>

<form method="POST">
    <label>Noise Level:</label><br>
    <input type="range" min="0" max="50" name="noise" class="slider" value="{{noise}}">
    <p>Value: {{noise}}</p>
    <input type="submit" value="Update">
</form>

<img src="data:image/png;base64,{{img}}">

<h3>Mode: {{mode}}</h3>

</body>
</html>
"""

current_noise = 8

@app.route('/', methods=['GET', 'POST'])
def index():
    global current_noise

    if request.method == 'POST':
        current_noise = int(request.form['noise'])
        if ser:
            ser.write(f"N{current_noise}\n".encode())  # 🔥 send to ESP32

    img, mode = generate_plot()
    return render_template_string(HTML, img=img, mode=mode, noise=current_noise)

# ================================
# PLOT
# ================================
def generate_plot():
    plt.style.use("dark_background")
    fig = plt.figure(figsize=(10,8))

    x = list(range(len(message_data)))

    # 1. SIGNALS
    ax1 = plt.subplot(2,2,1)
    ax1.plot(x, message_data, label="Message")
    ax1.plot(x, carrier_data, label="Carrier")
    ax1.plot(x, modulated_data, label="Modulated")
    ax1.plot(x, demod_data, label="Demod")
    ax1.plot(x, noise_data, label="Noise")
    ax1.set_title("Signals")
    ax1.legend()
    ax1.grid()

    # 2. ERROR
    ax2 = plt.subplot(2,2,2)
    ax2.plot(x, error_data)
    ax2.set_title("Error")
    ax2.grid()

    # 3. SNR
    ax3 = plt.subplot(2,2,3)
    ax3.plot(x, snr_data)
    ax3.set_title("SNR (dB)")
    ax3.grid()

    # 4. MODE
    ax4 = plt.subplot(2,2,4)
    ax4.axis('off')
    mode = mode_data[-1] if mode_data else "N/A"
    ax4.text(0.3, 0.5, f"MODE:\n{mode}", fontsize=18)

    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    plt.close()
    buf.seek(0)

    return base64.b64encode(buf.read()).decode(), mode

# ================================
# WHATSAPP FIXED
# ================================
def send_whatsapp(msg):
    try:
        print("📱 Switching to WhatsApp...")

        pyautogui.hotkey('ctrl', '1')  # WhatsApp tab
        time.sleep(1.5)

        pyperclip.copy(msg)
        pyautogui.hotkey('ctrl', 'v')
        time.sleep(0.5)
        pyautogui.press('enter')

        print("✅ Sent")

        time.sleep(1)
        pyautogui.hotkey('ctrl', '2')  # Back to dashboard

    except Exception as e:
        print("❌ Send failed:", e)

# ================================
# BACKGROUND THREAD
# ================================
def sender():
    time.sleep(15)

    while True:
        try:
            if len(message_data) > 10:
                avg_snr = sum(snr_data)/len(snr_data)
                avg_noise = sum(noise_data)/len(noise_data)
                mode = mode_data[-1] if mode_data else "N/A"

                msg = f"""📊 Vital Update {datetime.now().strftime('%H:%M:%S')}

Noise: {avg_noise:.2f}
SNR: {avg_snr:.2f} dB
Mode: {mode}
"""

                send_whatsapp(msg)

            time.sleep(SEND_INTERVAL)

        except Exception as e:
            print("Thread error:", e)

# ================================
# MAIN
# ================================
def main():
    print("🚀 Starting system...")

    if input("Open WhatsApp (tab1) + localhost (tab2)? (y/n): ") != 'y':
        return

    connect()

    threading.Thread(target=sender, daemon=True).start()
    threading.Thread(target=lambda: app.run(debug=False), daemon=True).start()

    while True:
        read_data()
        time.sleep(0.02)

if __name__ == "__main__":
    main()
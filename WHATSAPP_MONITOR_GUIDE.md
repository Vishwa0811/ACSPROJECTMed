# WhatsApp Medical Graph Monitor - Quick Start

## What This Does
- ✅ Connects to your ESP32 and reads vital signs
- ✅ Creates graphs every 5 minutes
- ✅ **Automatically sends graphs to +91 9884459716**
- ✅ No manual contact selection needed!
- ✅ Much simpler than the Flutter app!

---

## Step 1: Prepare ESP32 (IMPORTANT)

Make sure your ESP32 uploads correctly with the current `src/main.cpp`

Run in PlatformIO:
```
pio run --target upload
```

✓ You should see "Upload complete" message

---

## Step 2: (Optional) Update Bluetooth in ESP32

If you want the mobile app support later, add Bluetooth to `src/main.cpp`:

In `setup()` add:
```cpp
#include <BluetoothSerial.h>
BluetoothSerial SerialBT;
```

In `setup()` after Serial.begin():
```cpp
SerialBT.begin("ESP32_Medical");
```

Change Serial output to:
```cpp
Serial.println(output);
SerialBT.println(output);
```

But this is **optional** for WhatsApp monitoring.

---

## Step 3: Install Brave Browser

Download from: https://brave.com/download/

This is needed to automate WhatsApp Web.

---

## Step 4: Run WhatsApp Monitor

Open terminal and run:
```bash
python whatsapp_monitor.py
```

---

## Step 5: Setup WhatsApp Web (Automatic!)

1. **Brave will automatically open** with WhatsApp Web
2. **Scan the QR code** with your phone
3. **Press Enter** in terminal when you've scanned
4. **Program automatically finds** +91 9884459716 and selects it
5. **Graphs start sending** every 5 minutes automatically!

No manual contact selection needed! ✨

---

## What Happens Next

✅ Monitor starts collecting data from ESP32
✅ Every 5 minutes, a graph is created
✅ Graph is automatically sent to the WhatsApp contact
✅ This repeats forever until you press Ctrl+C

---

## Graph Shows

📊 **4 Charts in one image:**
- **Signal Chart**: Message, Modulated, Demodulated signals
- **Noise Level**: Real-time noise graph
- **SNR (dB)**: Signal-to-Noise Ratio
- **Statistics**: Averages and timestamp

---

## Troubleshooting

### "Brave browser not found"
- Make sure Brave is installed
- If installed in different location, edit line 16 in `whatsapp_monitor.py` with correct path

### "No connection to ESP32"
- Check COM port (should be COM6, change line 14 if different)
- Verify USB cable is connected
- Check if ESP32 is powered on

### "WhatsApp automation not working"
- Make sure you completed Step 5 (scanned QR code and pressed Enter)
- Keep the Brave window visible and active (don't minimize)
- Program automatically selects the contact - just let it work!
- If contact search fails, make sure you're logged into WhatsApp
- Try restarting the program

### "Contact not found"
- Verify the contact +91 9884459716 exists on your WhatsApp
- If it's a different number, edit line 16 in `whatsapp_monitor.py`
- Program searches by phone number automatically

---

## File Structure

```
modulation_project/
├── whatsapp_monitor.py         ← Run this file
├── plot_signals.py             ← (Used before, not needed now)
├── platformio.ini
├── src/
│   └── main.cpp
├── current_graph.png           ← Downloads here automatically
└── ... (other folders)
```

---

## Configuration (Optional)

Edit `whatsapp_monitor.py` to change:

**Line 13:** Change COM port
```python
COM_PORT = 'COM6'  # Change to your port
```

**Line 15:** Change send interval (300 = 5 minutes)
```python
WHATSAPP_SEND_INTERVAL = 300  # Change this number
```

**Line 16:** Change recipient phone number
```python
WHATSAPP_NUMBER = '+91 9884459716'  # Phone number to always send to
```

---

## Key Features

✨ **Real-time data collection** - 50 FPS from ESP32
✨ **Automatic graph generation** - Professional looking charts
✨ **Automatic WhatsApp sending** - No manual work needed!
✨ **Always to +91 9884459716** - Fixed recipient
✨ **Minimal dependencies** - Just Python + Brave
✨ **Always running** - Continuous monitoring
✨ **Auto-contact selection** - Finds recipient automatically

---

## To Stop Monitor

Press **Ctrl + C** in terminal

---

**One command to run everything:**
```bash
python whatsapp_monitor.py
```

That's it! 🎉

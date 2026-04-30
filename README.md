# Direct WhatsApp Medical Monitor

This system automatically sends medical vital sign graphs via WhatsApp using a direct approach (no third-party APIs required).

## How It Works

1. **Direct WhatsApp Web**: Uses WhatsApp Web URLs to send messages directly
2. **Browser Automation**: Opens your default browser and sends automatically
3. **Real-time Monitoring**: Collects ESP32 data and generates graphs every minute

## Features

- ✅ **No API Keys Required** - Works directly with WhatsApp Web
- ✅ **Automatic Graph Generation** - Creates professional medical charts
- ✅ **Real-time Data** - 50 FPS data collection from ESP32
- ✅ **Reliable Sending** - Uses WhatsApp's own infrastructure
- ✅ **Fallback System** - Saves locally if sending fails

## Setup

1. **Install Dependencies** (already done):
   ```bash
   pip install pyautogui pyperclip matplotlib pyserial win10toast
   ```

2. **Configure**:
   - Set `COM_PORT` to your ESP32 port (default: 'COM6')
   - Set `WHATSAPP_NUMBER` to your target number (default: '+919884459716')

3. **Run**:
   ```bash
   python whatsapp_monitor.py
   ```

## What Happens

1. **System Ready**: Sends "System is ready!" message to WhatsApp
2. **Graph Generation**: Creates medical charts every 60 seconds
3. **Automatic Sending**: Opens browser and sends graphs via WhatsApp Web
4. **Continuous Monitoring**: Runs until stopped (Ctrl+C)

## Direct Approach Benefits

- **No Monthly Costs** - Unlike Twilio/API services
- **No Account Setup** - Just your WhatsApp account
- **Reliable** - Uses WhatsApp's own systems
- **Simple** - No complex API configurations

## Troubleshooting

- **Browser Opens**: Normal - WhatsApp Web opens automatically
- **Permission Denied**: Make sure ESP32 is connected
- **Send Fails**: Check internet connection and WhatsApp Web login

## Files

- `whatsapp_monitor.py` - Main monitoring script
- `plot_signals.py` - Real-time plotting (alternative)
- `src/main.cpp` - ESP32 firmware
- `current_graph.png` - Auto-generated graphs

Enjoy your automated medical monitoring system! 🏥📊
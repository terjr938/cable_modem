# Modem Diagnostics Logger

This script automates the process of fetching and downloading the `CableInfo.txt` diagnostics file from your Netgear NightHawk CM-3000 modem. It runs entirely headless (invisible browser) and will automatically loop through the refresh-download cycle continuously.

## Prerequisites

1. Ensure you have python installed.
2. Clone or open this repository, then install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Install the playwright browser binaries (This only needs to be done once):
   ```bash
   playwright install chromium
   ```

## Setup

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Open `.env` and configure your credentials:
   - `MODEM_URL`: Leave default `https://192.168.100.1/DocsisOffline.htm`
   - `MODEM_PASSWORD`: Place your modem's admin password here.
   - `POLL_INTERVAL_MINUTES`: Set to `5` for every five minutes, or change as desired.

## Running the Log

Start the script using python:
```bash
python modem_logger.py
```

The script will begin running and looping. You can press `Ctrl + C` in your terminal to stop it at any time.

Logs are saved as timestamped `.txt` files in the automatically created `logs/` directory inside this folder.
If an error occurs, the script will screenshot the invisible browser's last state and save it in the `logs/` directory so you can see what went wrong.

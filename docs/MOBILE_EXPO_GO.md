# Expo Go on a physical phone

This is a single-account local-network development demo with automatic connection.
No pairing code or phone login is required. Any native client on the same private
network can start a session for the configured demo account while enabled.
Canvas credentials remain server-side. This is not a production login.

## Configure and start

From the repository root:

```sh
source .venv/bin/activate
python -m scripts.configure_mobile
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

In another terminal:

```sh
cd frontend
npm ci
npx expo start --lan
```

Connect the phone and computer to the same Wi-Fi and Expo account. Scan the Expo
QR code and allow local-network access for Expo Go. The app discovers the computer
address from Expo and connects automatically, including after a full restart.
An in-memory one-hour session renews automatically. No secrets are bundled in Expo.
The existing web localhost cookie flow remains unchanged.

Keep the database, API and Expo running. Firewall rules or campus Wi-Fi isolation
can block device connections; use a private hotspot if necessary. Expo tunnel
does not tunnel the API; use LAN mode or set a reachable EXPO_PUBLIC_API_URL.

Set MOBILE_ACCESS_ENABLED=false and restart the API to disable this mode. Use
--host 127.0.0.1 when only computer access is needed. Public-network clients and
browser Origin requests cannot obtain a mobile session. Actual phone rendering
and local-network permission require confirmation on the device.

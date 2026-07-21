# Torque AI Diagnostics

A buildable Android Torque Pro plugin plus a FastAPI ingestion backend.

## What was fixed
- Uses the complete current Torque AIDL transaction order, not a trimmed incompatible interface.
- `StreamingService` is a real foreground Android service and owns its Torque binder.
- Uses `getPIDValuesAsDouble`, PID update timestamps, and stale-value filtering.
- Persists failed batches to an on-device JSONL queue and retries them.
- Adds configurable server URL and bearer token.
- Handles Android 12+ exported components, package visibility, notification permission, and foreground-service requirements.
- Includes a working authenticated `/api/ingest` endpoint and rule engine.

## Android build
1. Install Android Studio with SDK 35 and JDK 17.
2. Open this folder and run `./gradlew assembleDebug` (the included bootstrap script downloads Gradle 8.9).
3. Install `app/build/outputs/apk/debug/app-debug.apk` on the phone containing Torque Pro.
4. Open **Torque AI Diagnostics**, enter the backend URL and token, then enable streaming.

Before release builds, compare `app/src/main/aidl/.../ITorqueService.aidl` with Torque's canonical API URL. AIDL method order is ABI-significant.

## Backend
```bash
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export TORQUE_DEVICE_TOKEN='replace-this'
uvicorn main:app --host 0.0.0.0 --port 8000
```
For phone testing on the same Wi-Fi network, use `http://<computer-LAN-IP>:8000/api/ingest`. Production should use HTTPS.

## Important limitation
Enhanced GM PID names vary by the Torque PID pack and vehicle profile. The app logs the resolved names; tune `ENHANCED_NAME_HINTS` after seeing the truck's actual active PID list.

## Version 1.1 dashboard and history
The backend now stores telemetry in SQLite and serves a live dashboard at:

```text
http://<server-ip>:8000/
```

Added API routes:
- `GET /api/devices`
- `GET /api/latest`
- `GET /api/findings`
- `GET /api/sessions`

A new drive session is created automatically after a 15-minute data gap. The dashboard refreshes every five seconds and shows live gauges, an RPM trend, recent findings, and drive-session history.

The SQLite database is created at `backend/torque_ai.db`. Back it up or mount the backend directory as a Docker volume if you want persistent history across container replacements.

## Railway cloud deployment (v1.2)

The backend now supports both local SQLite and managed PostgreSQL. When `DATABASE_URL` is present, PostgreSQL is used automatically. Dashboard and read APIs can be protected with HTTP Basic authentication.

### Railway setup

1. Put this project in a GitHub repository.
2. In Railway, create a new project from that repository.
3. Set the service **Root Directory** to `/backend`.
4. Add a Railway PostgreSQL service to the same project.
5. In the backend service, add these variables:

```text
ENVIRONMENT=production
TORQUE_DEVICE_TOKEN=<long random device token>
TORQUE_ADMIN_USER=<dashboard username>
TORQUE_ADMIN_PASSWORD=<long random dashboard password>
DATABASE_URL=${{Postgres.DATABASE_URL}}
```

6. Generate a public domain under the backend service's Networking settings.
7. Configure the Android plugin endpoint as:

```text
https://<your-railway-domain>/api/ingest
```

8. Configure the Android plugin token to exactly match `TORQUE_DEVICE_TOKEN`.
9. Open `https://<your-railway-domain>/` and sign in with the admin credentials.

The public `/health` endpoint is used by Railway. API documentation is disabled when `ENVIRONMENT=production`.

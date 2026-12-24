# AlertCoach

AlertCoach is a native Android and iOS trade-alert companion. Every alert carries a pre-committed entry, stop, targets, thesis, and rules so the user sees the plan—not a blank chart—when the setup fires.

This monorepo contains:

- `android/` — Kotlin, Jetpack Compose, Hilt, Retrofit, Room, WorkManager, FCM, and RevenueCat.
- `ios/` — Swift 5.9, SwiftUI, URLSession, Core Data, APNs, Sign in with Apple/Google, and RevenueCat.
- `backend/` — FastAPI, async SQLAlchemy/PostgreSQL, Redis/ARQ, APScheduler, Yahoo price lookup, Gemini analysis, FCM, and APNs.
- `docker-compose.yml` — local PostgreSQL, Redis, migration, API, and worker services.

## Product behavior

Free accounts can arm up to three manual alerts. Pro (`$6.99/month`, entitlement ID `alertcoach_pro`) unlocks unlimited alerts, TradingView webhooks, alerts that never expire, AI analysis, history, and expectancy statistics. The backend enforces entitlements; client-side locks are only presentation.

An alert transitions through `armed → fired → logged`. Expiry and cancellation are terminal alternatives. Firing uses a row lock plus an atomic status transition, so duplicate TradingView deliveries cannot fire or notify the same alert twice.

## Quick start

Prerequisites: Docker Desktop, Python 3.12 for backend-only development, Android Studio with JDK 17, and macOS with Xcode 15+ plus [XcodeGen](https://github.com/yonaskolb/XcodeGen) for iOS development.

```bash
cp .env.example .env
docker compose up --build
```

The API is available at `http://localhost:8000`; development OpenAPI docs are at `http://localhost:8000/docs` and health is at `/health`.

Before any shared or production deployment, replace `JWT_SECRET` and `POSTGRES_PASSWORD`. Do not commit `.env`, push credentials, APNs keys, or mobile service configuration files.

## Backend development

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

Run validation with:

```bash
python -m pytest tests -q
python -m ruff check app tests
```

The API process sends the immediate fired notification. The ARQ worker generates/stores Pro AI analysis and sends the follow-up notification. APScheduler marks expired alerts once per minute.

### Environment variables

Copy `.env.example` and configure:

- `DATABASE_URL`, `REDIS_URL` — async PostgreSQL and Redis endpoints.
- `JWT_SECRET`, `JWT_EXPIRY_MINUTES` — backend access-token signing.
- `GOOGLE_CLIENT_IDS`, `APPLE_CLIENT_IDS` — JSON arrays of accepted OAuth audiences.
- `GEMINI_API_KEY`, `GEMINI_MODEL` — Gemini REST credentials and model. The default follows the requested `gemini-1.5-flash`; change the model through configuration without code edits if the account uses a newer compatible Flash model.
- `FIREBASE_CREDENTIALS_JSON` — Firebase service-account JSON, either inline or a readable file path.
- `APNS_KEY_ID`, `APNS_TEAM_ID`, `APNS_BUNDLE_ID`, `APNS_KEY_PATH`, `APNS_USE_SANDBOX` — APNs token authentication.
- `REVENUECAT_WEBHOOK_SECRET` — exact bearer secret configured in RevenueCat.
- `WEBHOOK_RATE_LIMIT_PER_MINUTE` — per-user webhook rate limit stored in Redis.

For Docker Compose, place the APNs key at `secrets/AuthKey.p8`; `secrets/` is mounted read-only into both the API and worker containers and is ignored by Git.

## TradingView integration

The app displays the user-specific URL:

```text
https://api.alertcoach.app/webhooks/alert/{webhook_token}
```

In TradingView:

1. Create an AlertCoach alert with source **TradingView**.
2. Open the matching TradingView alert and enable **Webhook URL**.
3. Paste the AlertCoach URL.
4. Paste this message exactly:

```json
{
  "ticker": "{{ticker}}",
  "price": {{close}},
  "alert_name": "{{alert_name}}"
}
```

The backend normalizes tickers, checks the configured `above`, `below`, or `crosses` condition, locks the first matching armed alert, commits it as fired, looks up the current Yahoo price, sends the immediate push, and queues Pro analysis. A second delivery sees no armed match, which makes webhook processing idempotent.

The mobile Webhook screen has an authenticated **Test webhook** action. Arm a Pro TradingView-source alert first; the test fires that alert at its configured trigger price.

Treat webhook URLs as secrets because the token identifies the account. Use TLS in production and rotate the user token if a URL is exposed.

## AI analysis

When a Pro alert fires, the worker submits only the user’s stored setup and current/trigger prices to Gemini. The prompt explicitly forbids invented volume, chart, news, or market claims. Gemini must return validated JSON with:

```json
{
  "setup_quality": "strong|moderate|weak",
  "take_trade": true,
  "reasoning": "...",
  "key_risk": "...",
  "slippage_note": null
}
```

The result is decision support, not financial advice. If Gemini is not configured, the worker stores a conservative unavailable assessment rather than fabricating analysis.

## Android setup

Open `android/` in Android Studio, or use the committed wrapper:

```bash
cd android
./gradlew :app:assembleDebug
./gradlew test
```

Add these values to the user-level `~/.gradle/gradle.properties` or an uncommitted project `gradle.properties`:

```properties
API_BASE_URL=https://api.alertcoach.app/
GOOGLE_WEB_CLIENT_ID=000000000000-example.apps.googleusercontent.com
REVENUECAT_ANDROID_API_KEY=goog_example
```

Download the Android `google-services.json` from Firebase and place it at `android/app/google-services.json`. The Google Services plugin activates automatically only when that file exists, keeping credential-free CI builds valid.

Configure Google OAuth with the Android SHA-1/SHA-256 fingerprints and use the web client ID as `GOOGLE_WEB_CLIENT_ID`; the backend must list the same audience in `GOOGLE_CLIENT_IDS`. Configure the RevenueCat offering with `monthly`, `yearly`, and `lifetime` packages attached to entitlement `alertcoach_pro`.

FCM data payloads must include:

```json
{"alert_id":"<uuid>","screen":"alert_detail"}
```

The notification service creates `alertcoach://alerts/{uuid}` and both cold and warm launches navigate directly to the detail screen. Release builds block cleartext HTTP; debug builds allow it for the Android emulator (`10.0.2.2`).

## iOS setup

On macOS:

```bash
cd ios
xcodegen generate
open AlertCoach.xcodeproj
```

In `ios/project.yml` or an Xcode configuration, set:

```text
DEVELOPMENT_TEAM = your Apple team ID
API_BASE_URL = https://api.alertcoach.app
REVENUECAT_IOS_API_KEY = appl_example
GOOGLE_IOS_CLIENT_ID = 000000000000-example.apps.googleusercontent.com
GOOGLE_REVERSED_CLIENT_ID = com.googleusercontent.apps.000000000000-example
```

Regenerate the project after changing `project.yml`. In Apple Developer:

1. Enable **Push Notifications** and **Sign in with Apple** for `app.alertcoach.mobile`.
2. Create an APNs `.p8` key and configure the matching key ID, team ID, and bundle ID on the backend.
3. Add the bundle ID to `APPLE_CLIENT_IDS`.
4. Add the iOS OAuth client to `GOOGLE_CLIENT_IDS` and configure its reversed URL scheme.

RevenueCat uses entitlement ID `alertcoach_pro` and displays the configured remote paywall on locked screens. APNs notification data must include `alert_id`; the app presents alert detail directly when the user taps the notification.

The checked-in `project.yml` is the source of truth. Generated `.xcodeproj` and `.xcworkspace` directories are ignored so package-resolution and signing changes do not create noisy diffs.

## RevenueCat webhook

Configure RevenueCat to send events to:

```text
https://api.alertcoach.app/webhooks/revenuecat
Authorization: Bearer <REVENUECAT_WEBHOOK_SECRET>
```

Set the RevenueCat app user ID to the AlertCoach user UUID. Initial purchase, renewal, uncancellation, and product-change events set `plan=pro`; expiration returns the user to `free`.

## Production checklist

- Serve the API only behind TLS and a trusted reverse proxy; set `ENVIRONMENT=production` to disable API docs.
- Use managed PostgreSQL and Redis with backups, encryption, authentication, and network isolation.
- Run `alembic upgrade head` exactly once per release before starting new API/worker containers.
- Store JWT, Firebase, APNs, Gemini, database, and RevenueCat secrets in the deployment secret manager.
- Use the production APNs host (`APNS_USE_SANDBOX=false`) for App Store builds.
- Configure Firebase/APNs credential rotation and alert on disabled device tokens or repeated push failures.
- Add Sentry or another error reporter via `SENTRY_DSN`, metrics, structured log shipping, and uptime checks.
- Review Yahoo Finance endpoint terms and reliability before commercial launch; swap `market_data.py` behind the existing service interface if a licensed provider is required.
- Publish privacy policy, terms, AI/financial disclaimers, account deletion, and data-retention behavior before store submission.

## API summary

Authenticated endpoints use `Authorization: Bearer <JWT>`:

```text
POST   /auth/google
POST   /auth/apple
DELETE /auth/account             # permanently deletes the authenticated account and data
GET    /alerts?status=armed
POST   /alerts
GET    /alerts/{id}
PUT    /alerts/{id}
DELETE /alerts/{id}
POST   /alerts/{id}/fire
POST   /alerts/{id}/log-outcome
GET    /market/quote/{ticker}
GET    /stats
POST   /devices/register
POST   /webhooks/test
POST   /webhooks/alert/{token}       # token-authenticated TradingView endpoint
POST   /webhooks/revenuecat          # RevenueCat bearer secret
```


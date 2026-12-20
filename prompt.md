# M3 — AlertCoach
### AI-Powered Trade Alert Companion — Know What to Do When the Alert Fires

---

## Pain Point
A trader sets a price alert on TradingView or their broker, the alert fires mid-session, and they freeze. They haven't pre-planned the trade. They scramble to pull up the chart, remember why they set the alert, figure out the key levels — and by the time they decide, the entry is gone or they've made an emotional, un-planned trade. The alert existed but the plan didn't.

## Solution
An app where you set alerts WITH your plan attached: entry trigger, stop loss, target, thesis, and rules. When the alert fires, push notification opens directly to a screen showing current price vs plan, AI-generated setup summary, and a one-tap trade log. Forces pre-commitment to a plan before the heat of the moment.

## Target Users
Swing traders and day traders who use price alerts but struggle to execute them with discipline.

## Monetization
- **Free**: 3 active alerts, manual price trigger (no webhook), no AI analysis
- **Pro ($6.99/mo — RevenueCat)**: Unlimited alerts, TradingView/broker webhook integration, AI setup analysis on fire, alert history with outcome tracking, R-expectancy stats

---

## 🏗️ Build Prompt

Build a production-ready native mobile app called **AlertCoach** for **Android (Kotlin + Jetpack Compose)** and **iOS (Swift + SwiftUI)** with a **FastAPI backend** for webhook handling and push dispatch. Deliver zipped monorepo `/android` + `/ios` + `/backend` + `README.md`.

### Tech Stack
- **Android**: Kotlin, Jetpack Compose, Hilt, Retrofit, Room (local cache), WorkManager, Firebase Cloud Messaging
- **iOS**: Swift 5.9, SwiftUI, URLSession, UNUserNotificationCenter, APNs, CoreData
- **Backend**: FastAPI, PostgreSQL, SQLAlchemy, Redis (rate limiting + webhook queue), APScheduler
- **Market Data**: Yahoo Finance free endpoint for live price on alert fire
- **AI**: Gemini Flash 1.5 — generates setup summary + action recommendation when alert fires
- **Auth**: Google Sign-In + Apple Sign-In → backend JWT
- **Push**: FCM (Android) + APNs (iOS)
- **Billing**: RevenueCat
- **Webhook endpoint**: `POST /webhooks/alert/{user_token}` — receives TradingView JSON alert payload and triggers push notification to user's device
- **Design**: Dark with amber `#f59e0b` accent. Alert-card UI — each alert is a card with status indicator (armed → fired → logged). Clean, decisive visual language. No clutter.

### Core Data Model

```python
# backend/models.py

class Alert(Base):
    __tablename__ = "alerts"
    id: str  # UUID
    user_id: str
    
    # What to watch
    ticker: str
    trigger_price: float
    trigger_condition: str    # 'above' | 'below' | 'crosses'
    
    # The Plan (filled in before alert is armed)
    entry_price: float
    stop_price: float
    target_price_1r: float
    target_price_2r: float
    direction: str            # 'long' | 'short'
    strategy_tag: str         # 'breakout'|'pullback'|'reversal'|'earnings'|'custom'
    thesis: str               # user's written thesis (max 280 chars)
    rules: str                # user's entry rules ("only take if volume > 1.5M")
    timeframe: str            # '1h'|'4h'|'daily'|'weekly'
    
    # State
    status: str = 'armed'     # 'armed'|'fired'|'expired'|'cancelled'|'logged'
    armed_at: datetime
    fired_at: datetime = None
    expires_at: datetime = None
    webhook_source: str = None  # 'tradingview'|'manual'|None
    
    # After fire
    trade_taken: bool = None
    actual_entry: float = None
    actual_exit: float = None
    actual_pnl: float = None
    outcome_notes: str = None

class User(Base):
    __tablename__ = "users"
    id: str
    google_id: str = None
    apple_id: str = None
    email: str
    plan: str = 'free'          # 'free'|'pro'
    revenuecat_id: str = None
    webhook_token: str          # unique token for TradingView webhook URL
    created_at: datetime
```

### Backend API

```
POST /auth/google               — Google Sign-In → JWT
POST /auth/apple                — Apple Sign-In → JWT
GET  /alerts                    — list user's alerts (filter: status)
POST /alerts                    — create alert
PUT  /alerts/{id}               — update alert (edit plan while armed)
DELETE /alerts/{id}             — cancel / delete
POST /alerts/{id}/fire          — manually fire alert (testing or manual trigger)
POST /alerts/{id}/log-outcome   — record trade taken + outcome
GET  /alerts/{id}               — single alert detail + AI analysis (generated on fire)
GET  /stats                     — expectancy, win rate, fired-but-skipped rate
POST /webhooks/alert/{token}    — TradingView webhook endpoint (no auth, keyed by token)
POST /devices/register          — register FCM/APNs token
POST /webhooks/revenuecat       — RevenueCat billing webhook
```

### TradingView Webhook Integration

**User's webhook URL:** `https://api.alertcoach.app/webhooks/alert/{user.webhook_token}`

**TradingView alert message template (user pastes this in TradingView alert):**
```json
{
  "ticker": "{{ticker}}",
  "price": {{close}},
  "alert_name": "{{alert_name}}"
}
```

**Backend webhook handler:**
```python
@app.post("/webhooks/alert/{token}")
async def receive_webhook(token: str, payload: dict):
    user = get_user_by_webhook_token(token)
    if not user: raise 404
    
    ticker = payload.get("ticker")
    fired_price = payload.get("price")
    
    # Find matching armed alert for this user + ticker
    alert = find_matching_alert(user.id, ticker, fired_price)
    if not alert: return {"status": "no_matching_alert"}
    
    # Mark fired
    alert.status = "fired"
    alert.fired_at = datetime.utcnow()
    
    # Fetch live price
    live_price = await fetch_live_price(ticker)
    
    # Generate AI analysis (async, non-blocking)
    asyncio.create_task(generate_ai_analysis(alert, live_price))
    
    # Send push notification immediately
    await send_push_notification(
        user=user,
        title=f"🔔 {ticker} Alert Fired — ${fired_price:.2f}",
        body=f"Your {alert.direction} setup triggered. Tap to see your plan.",
        data={"alert_id": alert.id, "screen": "alert_detail"}
    )
    
    return {"status": "processed"}
```

**AI Analysis on Fire (Gemini Flash):**
```python
async def generate_ai_analysis(alert: Alert, live_price: float):
    prompt = f"""
    A trader's price alert just fired. Analyze their pre-planned trade setup and give a brief assessment.
    
    Alert: {ticker} hit ${fired_price} (condition: {condition})
    Live price now: ${live_price}
    Direction: {direction}
    Entry: ${entry} | Stop: ${stop} | Target 1R: ${target_1r} | Target 2R: ${target_2r}
    Trader's thesis: "{thesis}"
    Entry rules: "{rules}"
    Timeframe: {timeframe}
    
    Respond in JSON only:
    {{
      "setup_quality": "strong"|"moderate"|"weak",
      "take_trade": true|false,
      "reasoning": "<2 sentences: does price action confirm the setup?>",
      "key_risk": "<1 sentence>",
      "slippage_note": "<note if live price differs meaningfully from trigger, else null>"
    }}
    """
    result = await call_gemini(prompt)
    store_alert_analysis(alert.id, result)
    # Send follow-up push if meaningful analysis
```

### App Screens

**Screen: Alert List (Home)**
```
┌─────────────────────────────────────┐
│  AlertCoach          [+ New Alert]  │
│                                     │
│  ARMED (2)                          │
│  ┌──────────────────────────────┐   │
│  │ 🟡 AAPL above $225.00        │   │
│  │  Long · Breakout · Daily     │   │
│  │  Entry: $225.50  Stop: $222  │   │
│  │  Target: $231  |  2R: $237   │   │
│  │  Armed 2h ago · expires 2d   │   │
│  └──────────────────────────────┘   │
│  ┌──────────────────────────────┐   │
│  │ 🟡 NVDA below $880.00        │   │
│  │  Short · Reversal · 4h       │   │
│  └──────────────────────────────┘   │
│                                     │
│  FIRED TODAY (1)                    │
│  ┌──────────────────────────────┐   │
│  │ 🔴 TSLA fired @ $238.50 🔔   │   │
│  │  Strong setup · Take trade   │   │
│  │  [Log Outcome]               │   │
│  └──────────────────────────────┘   │
│                                     │
│  HISTORY  (Pro)                     │
│  [12 past alerts  →]                │
└─────────────────────────────────────┘
```

**Screen: Create Alert**
- Step 1 — The Trigger:
  - Ticker input (with live price display from Yahoo Finance)
  - Condition: Above / Below / Crosses (segmented control)
  - Trigger price (tap to type or use +/- stepper)
  - Expires in: 1 day / 3 days / 1 week / Never (Pro)
  - Source: Manual (check price manually) | TradingView webhook (Pro)
  
- Step 2 — The Plan (this is the core UX differentiator):
  - Direction: Long / Short toggle
  - Entry Price field
  - Stop Price field (shows $ and % risk)
  - Target 1 (1R auto-calculated, editable)
  - Target 2 (2R auto-calculated, editable)
  - Strategy tag: pill selector
  - Thesis: text field "Why are you taking this trade?" (required, 10–280 chars)
  - Rules: text field "Only take if..." (optional)
  - Timeframe: segmented control
  
- "Arm Alert" button → validates all fields → creates in backend

**Screen: Alert Detail (opens from push notification)**
```
┌─────────────────────────────────────┐
│  ← Back       TSLA — FIRED 🔔       │
│                                     │
│  Triggered: $238.50  (above $238)   │
│  Live Now: $239.10  (▲ +0.25%)      │
│  Fired: 2 min ago                   │
│                                     │
│  YOUR PLAN                          │
│  Direction: LONG                    │
│  Entry: $239.00   Stop: $234.00     │
│  Target 1R: $244.00                 │
│  Target 2R: $249.00                 │
│  R-Risk: $5.00 / share              │
│                                     │
│  Thesis: "TSLA broke out of 3-week  │
│  consolidation on high volume.      │
│  Must close above $238."            │
│                                     │
│  Rules: "Only take if vol > 8M by   │
│  10 AM"                             │
│                                     │
│  ══ AI ASSESSMENT ══                │
│  Setup Quality: ⚡ STRONG            │
│  Recommendation: TAKE THE TRADE     │
│                                     │
│  "Price action confirms the thesis  │
│  — TSLA closed above $238 on 2×     │
│  average volume. Setup is valid."   │
│                                     │
│  Key Risk: Broad market sell-off    │
│  could invalidate. Check SPY.       │
│                                     │
│  ┌──────────┐   ┌─────────────────┐ │
│  │ ✅ TOOK  │   │ ❌ SKIPPED      │ │
│  │ THE TRADE│   │ (log reason)    │ │
│  └──────────┘   └─────────────────┘ │
└─────────────────────────────────────┘
```

**Screen: Log Outcome (after tapping TOOK THE TRADE)**
- Actual entry price
- Actual exit price (or "still open")
- Notes
- Auto-computes: P&L, R-multiple achieved
- Updates `trade_taken = true`, `actual_entry`, `actual_exit`

**Screen: Stats Dashboard (Pro)**
```
Alert Expectancy Stats
─────────────────────
Alerts Armed:       47
Alerts Fired:       31  (66% hit rate)
Trades Taken:       22  (71% of fired)
Trades Skipped:     9

Win Rate:           59%
Avg R Achieved:     1.42R
Expectancy:         +0.38R per fired alert

Top Skipped Reasons:
• "Missed entry" — 4 times
• "Low volume" — 3 times
• "Changed mind" — 2 times

Strategy Breakdown:
Breakout:  68% win  |  1.8R avg
Pullback:  51% win  |  1.1R avg
```

**Screen: Webhook Setup (Pro)**
- Displays unique webhook URL
- Copy button
- Step-by-step instructions for TradingView alert setup
- Test webhook button (fires a fake alert for testing)

### Paywall Logic
- **Free**: max 3 alerts total in `armed` state (count in backend). Block new alert creation at limit. No AI analysis (show placeholder card: "AI analysis available on Pro"). Manual trigger only.
- **Pro**: unlimited alerts, AI analysis, webhook integration, stats dashboard, alert history, expiry control.

### Deliverables
- `/android` — Kotlin + Compose, FCM, all screens, RevenueCat
- `/ios` — Swift + SwiftUI, APNs, all screens, RevenueCat
- `/backend` — FastAPI, webhook endpoint, AI analysis job, push dispatch
- `docker-compose.yml` — postgres + redis + backend
- `README.md` — webhook integration guide, how AI analysis works, push setup for FCM + APNs, env vars
- `.env.example`

The webhook endpoint must handle duplicate deliveries idempotently (same alert should not fire twice). Push notifications must deep-link directly to the alert detail screen.

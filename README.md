## Google Calendar - Telegram Helper Bot

![Python](https://img.shields.io/badge/Python-3.9+-blue?logo=python&logoColor=white)
![Telegram Bot](https://img.shields.io/badge/Telegram-Bot-2CA5E0?logo=telegram&logoColor=white)
![Google Calendar](https://img.shields.io/badge/Google-Calendar-4285F4?logo=google-calendar&logoColor=white)
![Status](https://img.shields.io/badge/status-experimental-orange)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)
![Code Style](https://img.shields.io/badge/code%20style-async-purple)
![Maintained](https://img.shields.io/badge/maintained-yes-green)

## Overview

This repository contains a small Telegram bot that records short-lived activities as events in a Google Calendar. The bot is an interactive helper: users pick an event type, optionally provide a name, then press a single button when the activity finishes. The bot calculates the start/end timestamps and inserts an event into the owner's primary Google Calendar.

Design goals: clarity, predictability, and scalability - the implementation is intentionally small and easy to reason about so it can be extended or integrated into larger systems.

## Contract

- Inputs: Telegram user interactions (commands, callback buttons, text messages).
- Outputs: Event inserted into Google Calendar (calendarId: `primary`).
- Success: event appears in Google Calendar with start/end times, summary, description and location when available.
- Failure modes: missing Telegram token, missing Google OAuth client secret, network/auth errors, or interrupted authentication flow.

## Features

- Interactive Telegram flow to choose event types (travel, sport, meal, home, important, waste).
- Automatic start/end time capture; single-button completion.
- Event color mapping per subtype and optional location/address injection from `address.txt`.
- Uses OAuth2 desktop flow for Google Calendar and stores credentials in `token.pickle` for reuse.

## Quick start (Windows / PowerShell)

1. Create a clean virtual environment and activate it:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Provide required secrets and files (see Configuration below).

4. Run the bot:

```powershell
python bot.py
```

The bot uses polling by default (`app.run_polling()`), so it runs in the foreground and logs to stdout.

## Prerequisites & files

Place these files in the repository root before running the bot:

- `token.txt` - Telegram Bot token from BotFather (single line, no newline characters beyond the token).
- `client_secret.json` - Google OAuth client credentials (OAuth 2.0 Client ID, Desktop application recommended).
- `address.txt` - optional: default location/address used for sport events.

Runtime artifacts created by the app (do not commit):

- `token.pickle` - OAuth tokens saved after the first successful Google authentication.

Recommended .gitignore additions (if not present):

```
token.txt
client_secret.json
token.pickle
```

## Configuration

- Google OAuth scope: `https://www.googleapis.com/auth/calendar` (already used in the code).
- Calendar: `primary` (hard-coded in the implementation).
- Timezone: `Europe/Berlin` is used when inserting events - change in source if you need a different default.

The bot reads the Telegram token with `open('token.txt').read().strip()` and will fail if the file is missing or empty.

## How it works (brief)

1. A user sends `/start`.
2. The bot shows inline buttons to select a type (travel | event).
3. On choice, the bot collects a name or subtype. When the user presses `Finish` the bot:
   - calculates the end timestamp,
   - maps a colorId based on subtype,
   - composes an event body and calls Google Calendar API to insert the event.

Authentication flow: on first run the Google OAuth desktop flow opens a browser; after consenting a `token.pickle` file is written.

## Dependencies

Dependencies are listed in `requirements.txt` and can be installed with `pip install -r requirements.txt`.

- python-telegram-bot==20.9
- google-api-python-client==2.126.0
- google-auth-oauthlib==1.2.0
- google-auth-httplib2==0.2.0

## Development notes

- Code style: keep handlers asynchronous (`async def`) and prefer the `telegram.ext.ApplicationBuilder` approach used in `bot.py`.
- The `user_data` structure is in-memory and not persisted - if you need multi-instance scaling, move to a shared store (Redis, DB).
- The app currently runs polling; for production consider a webhook-based approach behind a reliable web endpoint.

Edge cases to consider when extending:
- Multiple parallel sessions by the same user (race conditions).
- Long-running events and daylight saving time adjustments.
- Token refresh and revocation handling (refresh token is managed by google-auth when available).

## Troubleshooting

- Missing files: the bot will raise FileNotFoundError for `token.txt` or `client_secret.json` - verify file placement.
- Authentication errors: delete `token.pickle` and re-run to force a fresh OAuth flow.
- Permissions: ensure the Google project’s OAuth consent screen and scopes are correctly configured.
- If events do not appear, verify you are inserting into the expected calendar (`primary`) and check API quotas in the Google Cloud Console.

## Security

- Do NOT commit credentials. Keep `token.txt`, `client_secret.json`, and `token.pickle` out of version control.
- Consider using environment variables or a secrets manager in production instead of plaintext files.

## Contributing

Contributions are welcome but please follow these principles:

- Keep changes small and focused.
- Add tests or a short manual verification step for any behavior change.
- When changing data formats or calendar behavior, document the change in this README.

## Contact

Maintainer: Davyd Okaianchenko.

**GitHub:** [@mrEkso](https://github.com/mrEkso)  
**LinkedIn:** [Davyd Okaianchenko](https://www.linkedin.com/in/davyd-okaianchenko/)

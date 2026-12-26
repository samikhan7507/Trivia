<p align="center"><img src="frontend/logo.svg" width="96" alt="Triavia logo"></p>

# Triavia
Triage-support demo: FastAPI + scikit-learn backend (`backend/`, `model/`, `database/`) and a separate installable web app (`frontend/`).
**Educational only. Not a medical device. Trained on synthetic data. Adults only.**

## Screenshots
| Login | Assessment |
|---|---|
| ![Login](assets/screenshots/login.png) | ![Assessment](assets/screenshots/assess.png) |

| Model evaluation | Mobile |
|---|---|
| ![Model](assets/screenshots/model.png) | <img src="assets/screenshots/mobile.png" width="260" alt="Mobile view"> |

## Run locally
```bash
pip install -r requirements.txt
python model/train.py
uvicorn backend.main:app --port 8000          # terminal 1
python -m http.server 5500 -d frontend        # terminal 2
```
Open http://localhost:5500

## Admin login
Set `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `.env` (local) or in the Render dashboard. On the login page open **Admin sign in**.
Never commit `.env`. Use a long, new password before going public.

## Google login
1. Google Cloud Console → APIs & Services → OAuth consent screen: set it up and add yourself as a test user.
2. Credentials → Create OAuth client ID → Web application.
3. **Authorised JavaScript origins:** `http://localhost:5500` and your frontend URL.
4. Put the Client ID in `GOOGLE_CLIENT_ID` and restart the API. No client secret is needed.
Publish the consent screen to let other people sign in.

## Deploy (Render)
1. Push to GitHub, then Render → New → Blueprint. It creates `trivia-api` and `trivia-app`.
2. On `trivia-app` set `API_URL` to the API address (no trailing slash).
3. On `trivia-api` set `CORS_ORIGINS` to the app address, plus `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `GOOGLE_CLIENT_ID` and a PostgreSQL `DATABASE_URL`.
4. Redeploy both.

## Install on phone or laptop
Open the app link and press **Install**. On iPhone use Safari → Share → Add to Home Screen.

## Tests
`pip install -r requirements-dev.txt && pytest`

## Model
See `MODEL_CARD.md`. Retrain with `python model/train.py`. Optional tracking: `pip install mlflow`.

## Author
**Sami Khan**
- Email: samikhan57705@gmail.com
- LinkedIn: [samikhan07](https://www.linkedin.com/in/samikhan07)
- GitHub: [samikhan7507](https://github.com/samikhan7507)

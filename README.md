# Padho Aur Shikho India — Interfaith Wisdom Assistant

A modern, full-stack multi-faith AI assistant application that offers comparative perspectives across world faiths, philosophical wisdom, and spiritual teachings powered by Google Gemini.

---

## 🌟 Features

- **Multi-Faith Wisdom Comparisons**: Ask any philosophical, ethical, or spiritual question and receive insightful, side-by-side perspectives from diverse traditions (Hinduism, Buddhism, Christianity, Islam, Sikhism, Jainism, Taoism, and more).
- **Interactive Follow-ups & Counter Questions**: Drill deeper into any response with conversational follow-ups and AI debate capabilities.
- **Secure Authentication & OTP**: Account creation and passwordless OTP verification with email delivery, rate limiting, and secure token management.
- **Modern Responsive UI**: Built with Ionic & Angular standalone components, phosphor icon integration, and glassmorphic aesthetics.
- **Voice & Multimodal Support**: Interactive voice input and speech synthesis capabilities.
- **Favorites & Bookmarks**: Save, organize, and revisit meaningful responses anytime.

---

## 🏗️ Architecture & Project Structure

```
chatbotApp/
├── src/                        # Ionic + Angular Frontend
│   ├── app/
│   │   ├── home/               # Main chat experience & faith cards
│   │   ├── login/              # OTP authentication & user login
│   │   ├── about/              # About & mission statement
│   │   └── privacy/            # Privacy policy & data protection
│   ├── environments/           # Environment configuration
│   └── theme/                  # Global styles & design system tokens
│
├── padho-backend-python/       # Python FastAPI Backend
│   ├── auth.py                 # JWT & OTP authentication routes
│   ├── database.py             # MongoDB connection & local fallback
│   ├── gemini_proxy.py         # Google Gemini API proxy & prompt engineering
│   ├── mailer.py               # SMTP email delivery for OTP verification
│   ├── main.py                 # FastAPI application entrypoint & middleware
│   ├── models.py               # Pydantic schemas & data models
│   ├── rate_limiter.py         # Rate limiting & abuse protection
│   ├── requirements.txt        # Python backend dependencies
│   └── .env.example            # Environment variables template
│
├── angular.json                # Angular CLI configuration
├── capacitor.config.ts         # Capacitor mobile runtime settings
├── proxy.conf.json             # Dev server reverse-proxy configuration
└── package.json                # Frontend dependencies and npm scripts
```

---

## 🚀 Getting Started

### Prerequisites

- **Node.js** (v18.x or v20.x recommended) and **npm**
- **Python** (3.10+ recommended)
- **Git**

---

### 1. Backend Setup (`padho-backend-python`)

1. Open a terminal and navigate to the backend directory:
   ```bash
   cd padho-backend-python
   ```

2. Create and activate a Python virtual environment:
   ```bash
   # Windows (PowerShell)
   python -m venv venv
   .\venv\Scripts\Activate.ps1

   # macOS / Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Install the required Python packages:
   ```bash
   pip install -r requirements.txt
   ```

4. Configure your environment variables:
   - Copy `.env.example` to `.env`:
     ```bash
     copy .env.example .env     # Windows
     cp .env.example .env       # macOS / Linux
     ```
   - Open `.env` and fill in your keys:
     - `GEMINI_API_KEY`: Your Google AI Studio API key
     - `JWT_SECRET`: A secure random secret string
     - `EMAIL_USER` & `EMAIL_PASS`: Gmail address and App Password for OTP emails
     - `MONGO_URI`: (Optional) MongoDB Atlas connection string, or leave blank to use the built-in local JSON database.

5. Start the backend server:
   ```bash
   uvicorn main:app --reload --port 5000
   ```
   The backend API will run on `http://localhost:5000`.

---

### 2. Frontend Setup (`chatbotApp`)

1. Return to the root project directory:
   ```bash
   cd ..
   ```

2. Install Node.js dependencies:
   ```bash
   npm install
   ```

3. Start the development server with proxying enabled:
   ```bash
   npm start
   ```
   The app will start at `http://localhost:4200` (or `http://localhost:8100`). The Angular dev proxy will automatically route `/api` and `/auth` requests to the FastAPI backend running on port 5000.

---

## 🔐 Security Best Practices

- **Never commit `.env` files**: All secrets, credentials, and API keys are strictly excluded via `.gitignore`.
- **CORS Restricted**: API endpoints only accept requests from authorized client origins.
- **Rate Limiting**: Integrated protections prevent brute force on authentication and chat endpoints.

---

## 📄 License

This project is licensed under the MIT License.

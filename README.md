# PureMeadow — Milk Dairy Farm Management System

Full-stack web application built with **Angular 20**, **Python (FastAPI)**, and **MongoDB**.

## One-Click Windows Setup & Run

1. **Extract** the ZIP file to any folder.
2. **Double-click `setup.bat`** to automatically install all required Python packages (`backend/requirements.txt`) and Angular packages (`frontend/package.json`), create `backend/.env` if missing, and check MongoDB status.
3. **Double-click `start.bat`** to start both the FastAPI backend (`http://127.0.0.1:8000`) and Angular frontend (`http://localhost:4200`), and open the app in your browser.

### Prerequisites
- **Python 3.10+** (installed and added to PATH, or Anaconda)
- **Node.js 20.19+ / 22.12+ / 24.x LTS** (with `npm`)
- **MongoDB Community Server** running locally on `mongodb://127.0.0.1:27017`

---

## Demo Credentials (Pre-seeded on startup)

| Role | Email | Password | Dashboard Route |
|---|---|---|---|
| **Admin** | `admin@puremeadow.com` | `Admin@123` | `/admin` |
| **Storekeeper** | `storekeeper@puremeadow.com` | `Store@123` | `/storekeeper` |
| **Customer** | `customer@puremeadow.com` | `Customer@123` | `/customer` |

*(Extra seeded customers: `vikram.nair@example.com` and `ananya.iyer@example.com` with password `Customer@123`.)*

## Architecture

- **Backend (`/backend`)**: FastAPI REST API + PyMongo + JWT (`PyJWT`) + `bcrypt` + Pydantic v2 validation + auto-seeded MongoDB (`milk_dairy_farm`).
  - Collections: `users`, `products`, `orders`, `subscriptions`, `subscription_plans`, `milk_logs`, `wastage_logs`, `activity_logs`.
- **Frontend (`/frontend`)**: Angular 20 standalone components, SCSS dairy design system (white, soft cream, sky blue & meadow green accents), JWT HTTP interceptor, role-based route guards, and Chart.js analytics.

## Manual Run Commands

### 1. Start the FastAPI Backend
```powershell
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
- API Docs (Swagger): `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/api/health`

### 2. Start the Angular Frontend
```powershell
cd frontend
npm install
npm start
```
- App URL: `http://localhost:4200`

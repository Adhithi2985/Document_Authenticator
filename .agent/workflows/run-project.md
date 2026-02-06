---
description: How to run the AL Authenticator project (Backend & Frontend)
---

### 1. Prerequisites
Ensure you have **Python 3.10+** and **Node.js** installed.

### 2. Setup AI API Key (Required for full verification)
1. Create a file named `.env` in the `backend/` directory.
2. Add your Gemini API key:
   ```env
   GEMINI_API_KEY=your_google_ai_api_key_here
   ```

### 3. Start the Backend
Open a terminal in the project root and run:
```bash
# Install dependencies (only once)
pip install -r backend/requirements.txt

# Start the FastAPI server
uvicorn backend.main:app --reload
```
The backend will be running at `http://127.0.0.1:8000`.

### 4. Start the Frontend
Open a **new** terminal in the project root and run:
```bash
# Navigate to frontend
cd frontend

# Install dependencies (only once)
npm install

# Start the Vite development server
npm run dev
```
The frontend will be running at `http://localhost:5173`.

### 5. Access the App
Open your browser and navigate to `http://localhost:5173`.
- Click **Dashboard**.
- Drag and drop **any** document (ID, Invoice, Certificate, etc.) to scan it dynamically.

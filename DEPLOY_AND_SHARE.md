# Share Your PRS Peer Review App (One Link)

You can run the app so **one URL** serves both the website and the API. Share that link with others.

---

## Option 1: Share on your local network (quick)

Run the app in production mode on your Mac. Others on the **same Wi‑Fi** can open the link.

### Steps

1. **Build the frontend and copy to backend**
   ```bash
   cd /Users/vinodhinirajasekar/Downloads/PEERReview
   ./scripts/build_for_production.sh
   ```

2. **Start the app in production mode**
   ```bash
   ./scripts/run_production.sh
   ```

3. **Get your Mac’s IP**
   - System Settings → Network → Wi‑Fi → Details → IP address (e.g. `192.168.1.5`)

4. **Share this link**
   - On your Mac: **http://localhost:8000**
   - On other devices (same Wi‑Fi): **http://YOUR_IP:8000**  
     Example: **http://192.168.1.5:8000**

Anyone on the same network can open that URL in a browser.

---

## Option 2: Share over the internet (ngrok)

Use [ngrok](https://ngrok.com) to get a **public URL** (e.g. `https://abc123.ngrok.io`) that points to your computer.

1. Install ngrok: https://ngrok.com/download  
2. Run the app in production (Option 1, steps 1–2).
3. In another terminal:
   ```bash
   ngrok http 8000
   ```
4. Copy the **HTTPS** URL ngrok shows (e.g. `https://abc123.ngrok-free.app`) and share it.

**Note:** With a free ngrok account the URL changes each time you restart ngrok.

---

## Option 3: Deploy online (Render – free tier)

Deploy to [Render](https://render.com) so the app has a **permanent URL** (e.g. `https://prs-peer-review.onrender.com`).

### Steps

1. Push your project to **GitHub** (if it isn’t already).

2. Go to **https://render.com** and sign up / log in.

3. **New → Web Service**.

4. Connect the GitHub repo that contains this project.

5. **Configure**
   - **Environment:** Docker (or use the build/start commands below if you prefer “Native Environment”).
   - **Build Command:** (leave default if using Docker)
   - **Start Command:** (leave default if using Docker)
   - **Environment variables:** Add:
     - `PRODUCTION` = `1`
     - `OPENAI_API_KEY` = your OpenAI API key (mark as Secret)

6. If you **don’t use Docker**, set:
   - **Build Command:**
     ```bash
     pip install -r backend/requirements.txt && cd frontend && npm ci && VITE_API_BASE= npm run build && mkdir -p ../backend/static && cp -r dist/* ../backend/static/
     ```
   - **Start Command:**
     ```bash
     cd backend && PRODUCTION=1 uvicorn app.main:app --host 0.0.0.0 --port $PORT
     ```
   - **Root Directory:** leave blank (repo root).

7. Click **Create Web Service**. Render will build and deploy.

8. When it’s live, copy the URL (e.g. `https://prs-peer-review.onrender.com`) and share it.

**Note:** On the free tier the service may sleep after inactivity; the first open after that can be slow.

---

## Option 4: Run with Docker locally

If you have Docker installed:

```bash
cd /Users/vinodhinirajasekar/Downloads/PEERReview
docker build -t prs-peer-review .
docker run -p 8000:8000 -e OPENAI_API_KEY=your_key_here prs-peer-review
```

Then open **http://localhost:8000**. To share on the same network, use **http://YOUR_IP:8000** as in Option 1.

---

## Summary

| Option              | Best for              | Link type        |
|---------------------|------------------------|------------------|
| 1. Local network    | Quick share at home    | Same Wi‑Fi only  |
| 2. ngrok            | Temporary public link  | Changes on restart (free) |
| 3. Render           | Permanent public app   | Stable URL      |
| 4. Docker           | Running in a container | Same as 1 or 2  |

After deployment, **one link** is enough: anyone who opens it gets the full PRS Peer Review app (upload PDF, generate review).

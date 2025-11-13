# Free Deployment Guide - Medical Feedback Analysis Platform

Yeh guide aapko free platforms par deploy karne mein madad karegi. Sabse best options:

## 🚀 Free Hosting Options

### 1. **Railway** (Recommended) ⭐
- ✅ Free tier: $5 credit/month
- ✅ Automatic PostgreSQL database
- ✅ Easy deployment from GitHub
- ✅ WebSocket support (Socket.IO)
- ✅ Environment variables support
- ✅ Auto HTTPS

### 2. **Render**
- ✅ Free tier available
- ✅ Free PostgreSQL database
- ✅ WebSocket support
- ✅ Auto HTTPS
- ✅ Easy GitHub integration

### 3. **Fly.io**
- ✅ Free tier: 3 shared VMs
- ✅ PostgreSQL support
- ✅ WebSocket support
- ✅ Global deployment
- ⚠️ Slightly more complex setup

### 4. **PythonAnywhere**
- ✅ Free tier available
- ⚠️ Limited (no WebSocket support for free tier)
- ⚠️ Limited database options

**Best Choice: Railway ya Render** (Both support all features)

---

## 📋 Deployment Option 1: Railway (Recommended)

### Step 1: Railway Account Setup

1. **Railway par account banayein:**
   - Visit: https://railway.app
   - "Start a New Project" click karein
   - GitHub se login karein

2. **New Project create karein:**
   - "New Project" button
   - "Deploy from GitHub repo" select karein
   - Apni GitHub repository select karein

### Step 2: Database Setup

1. **PostgreSQL add karein:**
   - Project mein "New" button
   - "Database" select karein
   - "Add PostgreSQL" click karein
   - Database automatically create ho jayega

2. **Database URL copy karein:**
   - PostgreSQL service click karein
   - "Connect" tab mein "DATABASE_URL" copy karein
   - Yeh automatically environment variable mein add ho jayega

### Step 3: Environment Variables Setup

Railway project mein "Variables" tab mein yeh add karein:

```env
# Core Configuration
SECRET_KEY=YOUR_GENERATED_SECRET_KEY_HERE
GOOGLE_API_KEY=YOUR_GOOGLE_API_KEY

# Environment
ENVIRONMENT=production

# CORS (Railway URL use karein)
ALLOWED_ORIGINS=https://your-app-name.railway.app

# Rate Limiting
RATE_LIMIT_PER_MINUTE=60
RATE_LIMIT_PER_HOUR=1000

# Admin Bootstrap
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=StrongPassword123

# Server Settings
AUTO_OPEN_BROWSER=0
PORT=8000
```

**Important:**
- `SECRET_KEY` generate karein: `python -c "import secrets; print(secrets.token_urlsafe(64))"`
- `ALLOWED_ORIGINS` mein Railway URL add karein
- `DATABASE_URL` automatically Railway add karegi

### Step 4: Deployment Configuration

1. **Railway automatically detect karega** - FastAPI project

2. **Build settings check karein:**
   - "Settings" tab mein
   - "Build Command": Auto-detect (leave empty)
   - "Start Command": `uvicorn app.main:asgi_app --host 0.0.0.0 --port $PORT`

3. **Deploy button click karein**

### Step 5: Custom Domain (Optional)

- "Settings" tab mein "Generate Domain" click karein
- Custom domain add kar sakte hain

### Step 6: Access Your App

- Railway dashboard mein "Open" button se app open karein
- URL: `https://your-app-name.railway.app`

---

## 📋 Deployment Option 2: Render

### Step 1: Render Account Setup

1. **Render par account banayein:**
   - Visit: https://render.com
   - "Get Started for Free" click karein
   - GitHub se login karein

2. **New Web Service:**
   - Dashboard se "New +" button
   - "Web Service" select karein
   - GitHub repository connect karein

### Step 2: Database Setup

1. **PostgreSQL database add karein:**
   - Dashboard se "New +" button
   - "PostgreSQL" select karein
   - Free tier select karein
   - Database create karein

2. **Database URL note karein:**
   - Database service click karein
   - "Connections" tab mein "Internal Database URL" copy karein
   - Web service mein environment variable mein add karein

### Step 3: Web Service Configuration

**Settings:**
- **Name**: Your app name
- **Environment**: Python 3
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `uvicorn app.main:asgi_app --host 0.0.0.0 --port $PORT`

### Step 4: Environment Variables

Web service settings mein "Environment" section mein add karein:

```env
DATABASE_URL=postgresql+asyncpg://[from database service]
SECRET_KEY=YOUR_GENERATED_SECRET_KEY
GOOGLE_API_KEY=YOUR_GOOGLE_API_KEY
ENVIRONMENT=production
ALLOWED_ORIGINS=https://your-app-name.onrender.com
RATE_LIMIT_PER_MINUTE=60
RATE_LIMIT_PER_HOUR=1000
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=StrongPassword123
AUTO_OPEN_BROWSER=0
PORT=8000
```

### Step 5: Deploy

- "Create Web Service" click karein
- First deployment 5-10 minutes lag sakta hai
- Auto HTTPS mil jayega

---

## 📋 Deployment Option 3: Fly.io (Advanced)

### Step 1: Install Fly CLI

```bash
# Windows PowerShell
iwr https://fly.io/install.ps1 -useb | iex

# Or download from: https://fly.io/docs/hands-on/install-flyctl/
```

### Step 2: Login to Fly.io

```bash
fly auth login
```

### Step 3: Create App

```bash
fly launch
```

### Step 4: Setup PostgreSQL

```bash
fly postgres create --name your-app-db
fly postgres attach your-app-db
```

### Step 5: Environment Variables

```bash
fly secrets set SECRET_KEY=your_secret_key
fly secrets set GOOGLE_API_KEY=your_google_key
fly secrets set ENVIRONMENT=production
fly secrets set ALLOWED_ORIGINS=https://your-app.fly.dev
fly secrets set ADMIN_EMAIL=admin@example.com
fly secrets set ADMIN_PASSWORD=password123
```

### Step 6: Deploy

```bash
fly deploy
```

---

## 🔧 Required Files for Deployment

### 1. Create `Procfile` (for Railway/Render)

```procfile
web: uvicorn app.main:asgi_app --host 0.0.0.0 --port $PORT
```

### 2. Create `runtime.txt` (Python version)

```txt
python-3.11.0
```

### 3. Update `.gitignore` (if not already)

```
.env
.venv/
__pycache__/
*.pyc
*.pyo
*.pyd
.Python
*.db
*.sqlite3
```

---

## ✅ Post-Deployment Checklist

1. **Environment Variables Verify:**
   - ✅ `SECRET_KEY` set hai aur 32+ characters hai
   - ✅ `GOOGLE_API_KEY` set hai
   - ✅ `DATABASE_URL` automatically set hua hai
   - ✅ `ENVIRONMENT=production` set hai
   - ✅ `ALLOWED_ORIGINS` mein app URL add kiya hai

2. **Database Check:**
   - ✅ Tables automatically create ho gaye hain
   - ✅ Admin user bootstrap ho gaya hai (if `ADMIN_EMAIL` set hai)

3. **App Test:**
   - ✅ Homepage load ho raha hai: `https://your-app-url.com`
   - ✅ API docs accessible: `https://your-app-url.com/docs`
   - ✅ Feedback submit kar sakte hain
   - ✅ Staff login kar sakte hain: `https://your-app-url.com/staff`

4. **Security Check:**
   - ✅ HTTPS enabled hai
   - ✅ CORS properly configured hai
   - ✅ All endpoints working hai

---

## 🐛 Common Issues & Solutions

### Issue 1: Database Connection Failed

**Solution:**
- Database URL check karein
- `DATABASE_URL` format: `postgresql+asyncpg://user:password@host:port/database`
- Railway/Render mein automatically correct format hota hai

### Issue 2: Socket.IO Not Working

**Solution:**
- WebSocket support enabled hai na check karein
- `ALLOWED_ORIGINS` mein correct URL add kiya hai na
- Browser console mein errors check karein

### Issue 3: Build Failed

**Solution:**
- `requirements.txt` update hai na check karein
- Python version check karein (3.9+ required)
- Build logs check karein platform dashboard mein

### Issue 4: Environment Variables Not Working

**Solution:**
- All variables properly set hain na check karein
- No quotes around values (Railway/Render automatically handle)
- Redeploy after adding variables

---

## 📊 Comparison: Free Platforms

| Feature | Railway | Render | Fly.io |
|---------|---------|--------|--------|
| Free Tier | $5/month | Limited | 3 VMs |
| PostgreSQL | ✅ Free | ✅ Free | ✅ Add-on |
| WebSocket | ✅ Yes | ✅ Yes | ✅ Yes |
| Auto HTTPS | ✅ Yes | ✅ Yes | ✅ Yes |
| Ease of Use | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| Setup Time | 5 min | 10 min | 15 min |

**Recommendation:** **Railway** for easiest setup, **Render** for good free tier

---

## 🔗 Quick Links

- **Railway**: https://railway.app
- **Render**: https://render.com
- **Fly.io**: https://fly.io
- **Google Gemini API**: https://makersuite.google.com/app/apikey

---

## 📝 Notes

1. **Free Tier Limits:**
   - Railway: $5 credit/month (usually enough for small apps)
   - Render: Free tier sleeps after inactivity (first request slow)
   - Fly.io: Limited resources on free tier

2. **Production Tips:**
   - Always use HTTPS (auto-enabled on these platforms)
   - Monitor usage to avoid unexpected charges
   - Set up proper logging
   - Regular backups (especially for database)

3. **Scaling:**
   - Start with free tier
   - Monitor usage
   - Upgrade when needed

---

## 🎉 Success!

Agar sab steps follow kiye hain, to aapka app live ho gaya hoga!

**Next Steps:**
1. Test all endpoints
2. Create admin user (if not auto-created)
3. Test Socket.IO real-time features
4. Share your app URL with users

**Need Help?** Check platform documentation or error logs in dashboard.


# 🚀 How to Run Your Farmer Animal Health Application

## Prerequisites
- Python 3.8+ installed
- MySQL Server running
- Git (optional, for cloning)

## Step-by-Step Setup

### 1. Database Setup
First, you need to set up your MySQL database:

```bash
# Connect to MySQL as root
mysql -u root -p

# Run the schema file to create database and tables
source backend/schema.sql
# OR if you're outside MySQL:
mysql -u root -p < backend/schema.sql
```

### 2. Environment Configuration
Create a `.env` file in your project root:

```bash
# Create .env file
touch .env  # Linux/Mac
# OR create it manually in Windows

# Add these contents to .env:
FLASK_SECRET_KEY=your-super-secret-key-here-12345
MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DB=cattle_healthcare
```

### 3. Python Environment Setup
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 4. Run the Application

#### Option A: Using the startup script (Recommended)
```bash
# Windows
start_app.bat

# Linux/Mac
chmod +x start_app.sh
./start_app.sh
```

#### Option B: Manual start
```bash
# Make sure virtual environment is activated
python index.py
```

### 5. Access the Application
- Open your web browser
- Go to: http://localhost:8080
- You should see the login page

## Test Login Credentials
- **Username**: `testuser`
- **Password**: `password123`

## Troubleshooting

### If MySQL connection fails:
1. Make sure MySQL is running
2. Check your `.env` file credentials
3. Verify database exists: `SHOW DATABASES;`

### If Python packages fail to install:
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### If port 8080 is busy:
Edit `index.py` and change the port:
```python
app.run(host='0.0.0.0', port=8081, debug=True)  # Change to port 8081
```

## Application Features
- ✅ User login/signup
- ✅ Dashboard with welcome message
- ✅ Chatbot interface
- ✅ Session management
- ✅ Responsive design

## Next Steps
1. Test the login functionality
2. Explore the dashboard
3. Try the chatbot (basic version works without AI setup)
4. For full AI chatbot, install additional dependencies and API keys

## Support
If you encounter issues:
1. Check the console output for error messages
2. Verify all prerequisites are installed
3. Ensure MySQL is running and accessible
4. Check that all required files exist




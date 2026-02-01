from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import sqlite3
import os
import uuid

# LangChain and LLM imports
try:
    from src.helper import download_hugging_face_embeddings
    from langchain_pinecone import PineconeVectorStore
    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain.chains import create_retrieval_chain
    from langchain.chains.combine_documents import create_stuff_documents_chain
    from langchain_core.prompts import ChatPromptTemplate
    from src.prompt import system_prompt
    CHATBOT_AVAILABLE = True
except ImportError:
    CHATBOT_AVAILABLE = False
    print("Chatbot dependencies not available. Install required packages to enable chatbot functionality.")

app = Flask(__name__)
app.secret_key = "super-secret-key"

# ---------------- SQLite Database Setup ---------------- #
def init_db():
    conn = sqlite3.connect('app.db')
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            role TEXT NOT NULL,
            location TEXT,
            profile_pic TEXT,
            password TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create conversations table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    # Create messages table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id)
        )
    ''')
    
    # Insert test user if not exists
    cursor.execute('SELECT COUNT(*) FROM users WHERE username = ?', ('testuser',))
    if cursor.fetchone()[0] == 0:
        cursor.execute('''
            INSERT INTO users (username, email, role, password) VALUES 
            (?, ?, ?, ?)
        ''', ('testuser', 'test@example.com', 'farmer', 'password123'))
    
    conn.commit()
    conn.close()

# Initialize database on startup
init_db()

# ---------------- Database Connection ---------------- #
def get_db_connection():
    conn = sqlite3.connect('app.db')
    conn.row_factory = sqlite3.Row
    return conn

# ---------------- Helper Functions ---------------- #
def save_message(conversation_id, role, content):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO messages (conversation_id, role, content)
        VALUES (?, ?, ?)
    """, (conversation_id, role, content))
    conn.commit()
    conn.close()

def get_messages(conversation_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT role, content, timestamp
        FROM messages
        WHERE conversation_id=?
        ORDER BY timestamp
    """, (conversation_id,))
    messages = cursor.fetchall()
    conn.close()
    return [dict(row) for row in messages]

def create_conversation(user_id, title="New Chat"):
    conversation_id = str(uuid.uuid4())
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO conversations (id, user_id, title)
        VALUES (?, ?, ?)
    """, (conversation_id, user_id, title))
    conn.commit()
    conn.close()
    return conversation_id

def get_user_conversations(user_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, title
        FROM conversations
        WHERE user_id=?
        ORDER BY id DESC
    """, (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# ---------------- Routes ---------------- #
@app.route('/')
def index():
    return render_template('login2.html')

# -------- Login --------
@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    user = cursor.fetchone()
    conn.close()

    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        return jsonify({
            'success': True,
            'user': {'id': user['id'], 'username': user['username']},
            'redirect': url_for('dashboard')
        })
    else:
        return jsonify({'success': False, 'error': 'Invalid username or password'}), 401

# -------- Signup --------
@app.route('/signup', methods=['POST'])
def signup():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    email = data.get('email', '')
    role = data.get('role', 'farmer')
    location = data.get('location', '')

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username=?", (username,))
    exists = cursor.fetchone()
    if exists:
        conn.close()
        return jsonify({'success': False, 'message': 'Username already exists'})

    cursor.execute("INSERT INTO users (username, email, role, location, password) VALUES (?, ?, ?, ?, ?)", 
                   (username, email, role, location, password))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': 'Signup successful. Please login!'})

# -------- Dashboard --------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    return render_template('dashboard.html', username=session['username'])

# -------- Chatbot --------
@app.route('/chatbot')
def chatbot():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    return render_template('chat.html')

# -------- Chatbot API Routes --------
@app.route("/new_conversation", methods=["POST"])
def new_conversation():
    if "user_id" not in session:
        return jsonify({"error": "Not logged in"}), 401
    user_id = session["user_id"]
    title = request.json.get("title", "New Chat")
    conversation_id = create_conversation(user_id, title)
    return jsonify({"conversation_id": conversation_id, "title": title})

@app.route("/list_conversations")
def list_conversations():
    if "user_id" not in session:
        return jsonify({"error": "Not logged in"}), 401
    conversations = get_user_conversations(session["user_id"])
    return jsonify(conversations)

@app.route("/get/<conversation_id>")
def get_conversation(conversation_id):
    if "user_id" not in session:
        return jsonify({"error": "Not logged in"}), 401

    user_id = session["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM conversations WHERE id=? AND user_id=?", (conversation_id, user_id))
    conv = cursor.fetchone()
    conn.close()

    if not conv:
        return jsonify({"error": "Not authorized"}), 403

    return jsonify(get_messages(conversation_id))

@app.route("/chat/<conversation_id>", methods=["POST"])
def chat(conversation_id):
    if "user_id" not in session:
        return jsonify({"error": "Not logged in"}), 401

    user_id = session["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM conversations WHERE id=? AND user_id=?", (conversation_id, user_id))
    conv = cursor.fetchone()
    conn.close()

    if not conv:
        return jsonify({"error": "Not authorized"}), 403

    msg = request.json.get("msg")
    if not msg:
        return jsonify({"error": "Message required"}), 400

    # Save user message
    save_message(conversation_id, "user", msg)

    # Generate chatbot response
    if CHATBOT_AVAILABLE and 'rag_chain' in globals():
        try:
            response = rag_chain.invoke({"input": msg})
            bot_reply = response["answer"]
        except Exception as e:
            bot_reply = f"Error generating response: {e}"
    else:
        # Simple rule-based responses for basic chatbot functionality
        msg_lower = msg.lower()
        if any(word in msg_lower for word in ['hello', 'hi', 'hey', 'greetings']):
            bot_reply = "Hello! I'm your animal health assistant. How can I help you today?"
        elif any(word in msg_lower for word in ['cow', 'cattle', 'bovine']):
            bot_reply = "For cattle health, I can help with nutrition, common diseases, breeding, and general care. What specific question do you have about your cows?"
        elif any(word in msg_lower for word in ['goat', 'sheep', 'caprine']):
            bot_reply = "For goat health, I can assist with feeding, vaccinations, parasite control, and common illnesses. What would you like to know about goat care?"
        elif any(word in msg_lower for word in ['disease', 'sick', 'illness', 'symptoms']):
            bot_reply = "I can help identify common animal health issues. Please describe the symptoms you're seeing, and I'll provide guidance on potential causes and treatments."
        elif any(word in msg_lower for word in ['vaccination', 'vaccine', 'immunization']):
            bot_reply = "Vaccination schedules are important for animal health. I can provide information about common vaccines for cattle and goats, including timing and administration."
        elif any(word in msg_lower for word in ['feed', 'feeding', 'nutrition', 'diet']):
            bot_reply = "Proper nutrition is crucial for animal health. I can help with feeding schedules, nutritional requirements, and feed quality for different types of livestock."
        elif any(word in msg_lower for word in ['breeding', 'reproduction', 'mating']):
            bot_reply = "Breeding management is important for healthy offspring. I can provide guidance on breeding cycles, pregnancy care, and reproductive health."
        elif any(word in msg_lower for word in ['thank', 'thanks']):
            bot_reply = "You're welcome! I'm here to help with all your animal health questions. Feel free to ask anything else!"
        else:
            bot_reply = "I'm here to help with animal health questions! You can ask me about cattle, goats, diseases, nutrition, breeding, vaccinations, or any other livestock-related topics. What would you like to know?"

    # Save bot message
    save_message(conversation_id, "assistant", bot_reply)

    return jsonify({
        "response": bot_reply,
        "memory": get_messages(conversation_id)
    })

# -------- Logout --------
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    print("Starting Farmer Animal Health Application...")
    print("Database: SQLite (app.db)")
    print("Test user: username='testuser', password='password123'")
    print("Access: http://localhost:8080")
    app.run(host='0.0.0.0', port=8080, debug=True)

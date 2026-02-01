from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import mysql.connector
from dotenv import load_dotenv
from mysql.connector import errors as mysql_errors
import os
import uuid
import pymysql
from flask_cors import CORS
# LangChain and LLM imports

# from routes.animal_mgmt import animal_bp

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

load_dotenv()
app = Flask(__name__)
CORS(app)  # Enable CORS for all routes
app.secret_key = os.getenv("FLASK_SECRET_KEY", "super-secret-key")

# Register Animal Blueprint
# app.register_blueprint(animal_bp, url_prefix="/animal_mgmt")

# ---------------- MySQL Connection ---------------- #
def get_db_connection():
    """Return a live DB connection.

    Tries mysql-connector first (native_password). If the server uses
    caching_sha2_password (common on MySQL 8), fall back to PyMySQL which
    supports it out-of-the-box.
    """
    try:
        return mysql.connector.connect(
            host=os.getenv("MYSQL_HOST", "localhost"),
            user=os.getenv("MYSQL_USER", "root"),
            password=os.getenv("MYSQL_PASSWORD", ""),
            database=os.getenv("MYSQL_DB", "cattle_health"),
            auth_plugin='mysql_native_password'
        )
    except mysql_errors.NotSupportedError:
        # Fallback: PyMySQL supports caching_sha2_password
        
        return pymysql.connect(
            host=os.getenv("MYSQL_HOST", "localhost"),
            user=os.getenv("MYSQL_USER", "root"),
            password=os.getenv("MYSQL_PASSWORD", ""),
            database=os.getenv("MYSQL_DB", "cattle_health"),
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False,
        )

def get_dict_cursor(conn):
    """Return a cursor that yields dict rows regardless of driver.

    - mysql-connector: use dictionary=True
    - PyMySQL: connection was created with DictCursor, so regular cursor() is fine
    """
    try:
        return conn.cursor(dictionary=True)
    except TypeError:
        # PyMySQL cursor() already uses DictCursor (set at connection)
        return conn.cursor()
    


####
# ---------------- Animal Management ---------------- #
@app.route('/animal_mgmt')
def animal_mgmt_page():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    return render_template('animal-mgmt.html', username=session.get('username', ''))


@app.route('/get_animals', methods=['GET'])
def get_animals():
    """Fetch all animals belonging to the logged-in user."""
    if 'user_id' not in session:
        return jsonify({'error': 'not logged in'}), 401

    user_id = session['user_id']
    conn = get_db_connection()
    cursor = get_dict_cursor(conn)
    cursor.execute("""
        SELECT id, name, type, age, health, photo, user_id
        FROM animals
        WHERE user_id = %s
    """, (user_id,))
    animals = cursor.fetchall()
    cursor.close()
    conn.close()

    return jsonify(animals)
@app.route('/add_animals', methods=['POST'])
def add_animal():
    if 'user_id' not in session:
        return jsonify({'error': 'not logged in'}), 401

    data = request.form  # use form because you are sending FormData from JS
    name = data.get('name')
    animal_type = data.get('type')
    age = data.get('age')
    health = data.get('health', 'Healthy')
    photo_file = request.files.get('photo')  # for file uploads

    # Save photo
    if photo_file:
        filename = f"static/uploads/{uuid.uuid4()}_{photo_file.filename}"
        photo_file.save(filename)
    else:
        filename = 'static/images/default.png'

    user_id = session['user_id']

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO animals (user_id, name, type, age, health, photo)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (user_id, name, animal_type, age, health, filename))
    conn.commit()
    cursor.close()
    conn.close()

    return jsonify({'success': True, 'message': 'Animal added successfully!'})

###
@app.route('/dashboard_data', methods=['GET'])
def dashboard_data():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401

    try:
        user_id = session['user_id']
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Recent 5 animals (ordered by id descending for newest first)
        cursor.execute("""
            SELECT id, name, type, health, age, photo
            FROM animals
            WHERE user_id = %s
            ORDER BY id DESC
            LIMIT 5
        """, (user_id,))
        recent_animals = cursor.fetchall()
        
        # Convert to list if needed
        if recent_animals and not isinstance(recent_animals, list):
            recent_animals = list(recent_animals)

        # Health statistics - correctly count all health statuses
        cursor.execute("""
            SELECT
                SUM(CASE WHEN health='Healthy' THEN 1 ELSE 0 END) AS healthy,
                SUM(CASE WHEN health IN ('Vaccination Due', 'Needs Vaccine') THEN 1 ELSE 0 END) AS needs_vaccine,
                SUM(CASE WHEN health='Sick' THEN 1 ELSE 0 END) AS sick,
                COUNT(*) AS total
            FROM animals
            WHERE user_id = %s
        """, (user_id,))
        stats = cursor.fetchone()
        
        # Ensure all values are at least 0
        if stats:
            stats['healthy'] = stats.get('healthy') or 0
            stats['needs_vaccine'] = stats.get('needs_vaccine') or 0
            stats['sick'] = stats.get('sick') or 0
            stats['total'] = stats.get('total') or 0
        else:
            stats = {'healthy': 0, 'needs_vaccine': 0, 'sick': 0, 'total': 0}

        cursor.close()
        conn.close()

        print(f"Dashboard data - Recent: {recent_animals}, Stats: {stats}")
        return jsonify({'recent': recent_animals, 'stats': stats})
    except Exception as e:
        print(f"Dashboard error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Server error: {str(e)}'}), 500


@app.route('/api/animals/<int:animal_id>', methods=['DELETE'])
@app.route('/delete_animal/<int:animal_id>', methods=['DELETE'])
def delete_animal(animal_id):
    """Delete an animal by ID."""
    if 'user_id' not in session:
        return jsonify({'error': 'not logged in'}), 401

    try:
        user_id = session['user_id']
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM animals WHERE id=%s AND user_id=%s", (animal_id, user_id))
        affected_rows = cursor.rowcount
        conn.commit()
        cursor.close()
        conn.close()

        if affected_rows == 0:
            return jsonify({'error': 'Animal not found or unauthorized'}), 404

        return jsonify({'success': True, 'message': 'Animal deleted successfully!'})
    except Exception as e:
        print(f"Delete animal error: {str(e)}")
        return jsonify({'error': f'Server error: {str(e)}'}), 500


# ---------------- Chatbot Setup ---------------- #
if CHATBOT_AVAILABLE:
    try:
        PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
        GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
        
        embeddings = download_hugging_face_embeddings()
        index_name = "medicalbot"
        
        docsearch = PineconeVectorStore.from_existing_index(
            index_name=index_name,
            embedding=embeddings
        )
        retriever = docsearch.as_retriever(search_type="similarity", search_kwargs={"k": 3})
        
        llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.4, max_tokens=500)
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", "{input}")
        ])
        question_answer_chain = create_stuff_documents_chain(llm, prompt)
        rag_chain = create_retrieval_chain(retriever, question_answer_chain)
    except Exception as e:
        print(f"Chatbot setup failed: {e}")
        CHATBOT_AVAILABLE = False

# Lazy initialization fallback for RAG
def ensure_rag_ready():
    global CHATBOT_AVAILABLE
    if CHATBOT_AVAILABLE and 'rag_chain' in globals():
        return True
    if not CHATBOT_AVAILABLE:
        return False
    try:
        # Attempt to re-init if imports were successful earlier but chain missing
        embeddings = download_hugging_face_embeddings()
        index_name = "medicalbot"
        docsearch = PineconeVectorStore.from_existing_index(index_name=index_name, embedding=embeddings)
        retriever = docsearch.as_retriever(search_type="similarity", search_kwargs={"k": 3})
        llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.4, max_tokens=500)
        prompt = ChatPromptTemplate.from_messages([("system", system_prompt), ("human", "{input}")])
        qa_chain = create_stuff_documents_chain(llm, prompt)
        globals()['rag_chain'] = create_retrieval_chain(retriever, qa_chain)
        return True
    except Exception as _:
        return False

# ---------------- Helper Functions ---------------- #
def save_message(conversation_id, role, content):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO messages (conversation_id, role, content)
        VALUES (%s, %s, %s)
    """, (conversation_id, role, content))
    conn.commit()
    cursor.close()
    conn.close()

def get_messages(conversation_id):
    conn = get_db_connection()
    cursor = get_dict_cursor(conn)
    cursor.execute("""
        SELECT role, content, timestamp
        FROM messages
        WHERE conversation_id=%s
        ORDER BY timestamp
    """, (conversation_id,))
    messages = cursor.fetchall()
    cursor.close()
    conn.close()
    return messages

def create_conversation(user_id, title="New Chat"):
    conversation_id = str(uuid.uuid4())
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO conversations (id, user_id, title)
        VALUES (%s, %s, %s)
    """, (conversation_id, user_id, title))
    conn.commit()
    cursor.close()
    conn.close()
    return conversation_id

def get_user_conversations(user_id):
    conn = get_db_connection()
    cursor = get_dict_cursor(conn)
    cursor.execute("""
        SELECT id, title
        FROM conversations
        WHERE user_id=%s
        ORDER BY id DESC
    """, (user_id,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

# ---------------- Routes ---------------- #
@app.route('/')
def index():
    return render_template('login2.html')

# -------- Login --------
@app.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')

        conn = get_db_connection()
        cursor = get_dict_cursor(conn)
        # Updated to match the actual database schema
        cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s", (username, password))
        user = cursor.fetchone()
        cursor.close()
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
    except Exception as e:
        print(f"Login error: {str(e)}")
        return jsonify({'success': False, 'error': f'Server error: {str(e)}'}), 500

# -------- Signup --------
@app.route('/signup', methods=['POST'])
def signup():
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        email = data.get('email', '')
        role = data.get('role', 'farmer')
        location = data.get('location', '')

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username=%s", (username,))
        exists = cursor.fetchone()
        if exists:
            cursor.close()
            conn.close()
            return jsonify({'success': False, 'message': 'Username already exists'})

        # Updated to match the actual database schema
        cursor.execute("INSERT INTO users (username, email, role, location, password) VALUES (%s, %s, %s, %s, %s)", 
                       (username, email, role, location, password))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'message': 'Signup successful. Please login!'})
    except Exception as e:
        print(f"Signup error: {str(e)}")
        return jsonify({'success': False, 'message': f'Server error: {str(e)}'}), 500

# -------- Dashboard --------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    return render_template('dashboard.html', username=session.get('username',''), city=session.get('location',''))

# -------- Profile --------
@app.route('/profile')
def profile_page():
    if 'user_id' not in session:
        return redirect('/login')
    return render_template('profile.html')
@app.route('/api/profile')
def get_user_profile(): 
    if 'user_id' not in session:
        return jsonify({'error': 'not logged in'}), 401

    user_id = session['user_id']
    conn = get_db_connection()
    cur = get_dict_cursor(conn)

    # match your database columns
    cur.execute("""
        SELECT id, username, email, role, location, created_at, profile_pic
        FROM users 
        WHERE id = %s
    """, (user_id,))
    user = cur.fetchone()
    cur.close()
    conn.close()

    if user:
        # rename to match your JS element IDs
        return jsonify({
            'id': user['id'],
            'name': user['username'],  # to show as profileName
            'email': user['email'],
            'role': user['role'],
            'address': user['location'],  # location acts as address
            'phone': user.get('phone', '—'),  # if you add phone later
            'joined': user['created_at'],  # or fetch from DB if exists
            'profile_pic': 'static/images/farmer.jpg'  # default
        })
    else:
        return jsonify({'error': 'User not found'}), 404

# -------- user photo upload --------
import os
from werkzeug.utils import secure_filename

UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/upload_profile_pic', methods=['POST'])
def upload_profile_pic():
    if 'user_id' not in session:
        return jsonify({'error': 'not logged in'}), 401

    if 'profile_pic' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['profile_pic']
    if file.filename == '' or not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type'}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    rel_path = f'/static/uploads/{filename}'

    # update MySQL
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET profile_pic=%s WHERE id=%s", (rel_path, session['user_id']))
    conn.commit()
    cursor.close()
    conn.close()

    return jsonify({'success': True, 'profile_pic': rel_path})


# -------- Chatbot --------
@app.route('/chatbot')
def chatbot():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    return render_template('chat.html', username=session.get('username',''))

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
    cursor = get_dict_cursor(conn)
    cursor.execute("SELECT * FROM conversations WHERE id=%s AND user_id=%s", (conversation_id, user_id))
    conv = cursor.fetchone()
    cursor.close()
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
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM conversations WHERE id=%s AND user_id=%s", (conversation_id, user_id))
    conv = cursor.fetchone()
    cursor.close()
    conn.close()

    if not conv:
        return jsonify({"error": "Not authorized"}), 403

    msg = request.json.get("msg")
    if not msg:
        return jsonify({"error": "Message required"}), 400

    # Save user message
    save_message(conversation_id, "user", msg)

    # Generate chatbot response (RAG first, fallback if not ready)
    if ensure_rag_ready():
        try:
            response = rag_chain.invoke({"input": msg})
            bot_reply = response["answer"]
        except Exception as e:
            bot_reply = f"Error generating response: {e}"
    else:
        # Minimal rule-based fallback to avoid crashes when AI deps are missing
        msg_lower = msg.lower()
        if any(word in msg_lower for word in ['hello', 'hi', 'hey', 'greetings']):
            bot_reply = "Hello! How can I help with your animal health questions today?"
        elif any(word in msg_lower for word in ['cow', 'cattle', 'bovine']):
            bot_reply = "For cattle health, I can discuss nutrition, diseases, vaccines, and breeding. What specifically about your cows?"
        elif any(word in msg_lower for word in ['goat', 'sheep', 'caprine']):
            bot_reply = "For goats, I can help on feeding, parasite control, vaccinations, and common illnesses. What would you like to know?"
        else:
            bot_reply = "I'm a basic assistant right now. Ask about cattle/goat health, vaccines, feeding, or breeding."

    # Save bot message
    save_message(conversation_id, "assistant", bot_reply)

    return jsonify({
        "response": bot_reply,
        "memory": get_messages(conversation_id)
    })

#------voice chatbot------
from modules.stt_module import transcribe_audio
from modules.tts_module import speak_text
import uuid, os

@app.route("/voice_chat/<conversation_id>", methods=["POST"])
def voice_chat(conversation_id):
    if "voice" not in request.files:
        return jsonify({"error": "No audio uploaded"}), 400

    voice_file = request.files["voice"]
    file_path = f"temp_{uuid.uuid4()}.webm"
    voice_file.save(file_path)

    try:
        # STT (Whisper)
        user_text = transcribe_audio(file_path)
        print("🎤 STT text:", user_text)

        if not user_text:
            return jsonify({"error": "Could not recognize speech"}), 400

        # Get chatbot response (reuse existing RAG logic)
        if ensure_rag_ready():
            response = rag_chain.invoke({"input": user_text})
            bot_reply = response.get("answer", "Sorry, I didn’t get that.")
        else:
            bot_reply = f"You said: {user_text}"

        print("🤖 Bot reply:", bot_reply)

        # TTS (gTTS)
        tts_file = f"static/tts/{uuid.uuid4()}.mp3"
        speak_text(bot_reply, tts_file)

        return jsonify({
            "response": bot_reply,
            "tts_path": "/" + tts_file
        })
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)


# ---------- Vet Finder Route ----------
from vetfinder import get_vet_recommendations
import pandas as pd
df = pd.read_csv("merged_with_city.csv")
cities = sorted(df['City'].dropna().unique())
@app.route("/vetfinder", methods=['GET', 'POST'])
def vetfinder():
    results = None
    if request.method == 'POST':
        city_name = request.form.get('city')
        results = get_vet_recommendations(city_name)
    return render_template("findvet2.html", results=results, cities=cities)


# -------- Logout --------
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)

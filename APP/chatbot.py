import uuid
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import mysql.connector
from dotenv import load_dotenv
import os

# LangChain and LLM imports
from src.helper import download_hugging_face_embeddings
from langchain_pinecone import PineconeVectorStore
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.chains import create_retrieval_chain
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain_core.prompts import ChatPromptTemplate
from src.prompt import system_prompt

# ---------------- Flask Setup ---------------- #
app = Flask(__name__)
load_dotenv()
app.secret_key = os.getenv("FLASK_SECRET_KEY", "super-secret-key")

# ---------------- MySQL Connection ---------------- #
def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DB", "cattle_healthcare")
    )

# ---------------- LLM Setup ---------------- #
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
    cursor = conn.cursor(dictionary=True)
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
    cursor = conn.cursor(dictionary=True)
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


# ---------------- Authentication ---------------- #
@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()  # parse JSON from fetch
    username = data.get("username")
    password = data.get("password")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE username=%s AND password_hash=%s", (username, password))
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    if user:
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        return jsonify({
            "success": True,
            "user": {"id": user["id"], "username": user["username"]},
            "redirect": url_for("dashboard")
        })
    else:
        return jsonify({"success": False, "error": "Invalid username or password"}), 401

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------------- Dashboard ---------------- #
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))
    return render_template("dashboard.html", username=session["username"])


# ---------------- Chatbot Page ---------------- #
@app.route("/chatbot")
def chatbot_page():
    if "user_id" not in session:
        return redirect(url_for("login"))
    user_id = session["user_id"]
    conversations = get_user_conversations(user_id)
    return render_template("chat.html", user_id=user_id, username=session["username"], conversations=conversations)


# ---------------- API Routes ---------------- #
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
    cursor = conn.cursor(dictionary=True)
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

    # Generate chatbot response (RAG)
    try:
        response = rag_chain.invoke({"input": msg})
        bot_reply = response["answer"]
    except Exception as e:
        bot_reply = f"Error generating response: {e}"

    # Save bot message
    save_message(conversation_id, "assistant", bot_reply)

    return jsonify({
        "response": bot_reply,
        "memory": get_messages(conversation_id)
    })


# ---------------- Main Entry ---------------- #
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)

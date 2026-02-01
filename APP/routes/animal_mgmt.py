from flask import Blueprint, render_template, request, jsonify, session, current_app
import mysql.connector
from mysql.connector import Error
import os
from werkzeug.utils import secure_filename

# Blueprint
animal_bp = Blueprint('animal_mgmt', __name__, template_folder='../templates', static_folder='../static')

# ---------- Render Page ----------
@animal_bp.route('/animal_mgmt')
def animal_mgmt_page():
    return render_template('animal-mgmt.html')


# ---------- DB CONNECTION ----------
def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", "password"),
        database=os.getenv("DB_NAME", "cattle_health")
    )


# ---------- ADD ANIMAL ----------
@animal_bp.route('/add_animal', methods=['POST'])
def add_animal():
    if 'user_id' not in session:
        return jsonify({"error": "User not logged in"}), 401

    user_id = session['user_id']
    name = request.form.get('name')
    a_type = request.form.get('type')
    age = request.form.get('age')
    health = request.form.get('health')
    photo = request.files.get('photo')

    if not all([name, a_type, age, health]):
        return jsonify({"error": "All fields required"}), 400

    photo_path = None
    if photo:
        filename = secure_filename(photo.filename)
        upload_folder = os.path.join(current_app.root_path, 'static', 'uploads')
        os.makedirs(upload_folder, exist_ok=True)
        photo_path = os.path.join('static', 'uploads', filename)
        photo.save(os.path.join(current_app.root_path, photo_path))

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO animals (user_id, name, type, age, health, photo)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (user_id, name, a_type, age, health, photo_path))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"message": "Animal added successfully!"})
    except Error as e:
        return jsonify({"error": str(e)}), 500


# ---------- GET ALL ANIMALS ----------
@animal_bp.route('/get_animals', methods=['GET'])
def get_animals():
    if 'user_id' not in session:
        return jsonify({"error": "User not logged in"}), 401

    user_id = session['user_id']
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM animals WHERE user_id = %s", (user_id,))
        animals = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(animals)
    except Error as e:
        return jsonify({"error": str(e)}), 500


# ---------- DELETE ANIMAL ----------
@animal_bp.route('/delete_animal/<int:animal_id>', methods=['DELETE'])
def delete_animal(animal_id):
    if 'user_id' not in session:
        return jsonify({"error": "User not logged in"}), 401

    user_id = session['user_id']
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Check animal ownership
        cursor.execute("SELECT photo FROM animals WHERE id = %s AND user_id = %s", (animal_id, user_id))
        result = cursor.fetchone()
        if not result:
            return jsonify({"error": "Animal not found or unauthorized"}), 404

        # Delete file
        if result[0]:
            photo_path = os.path.join(current_app.root_path, result[0])
            if os.path.exists(photo_path):
                os.remove(photo_path)

        cursor.execute("DELETE FROM animals WHERE id = %s AND user_id = %s", (animal_id, user_id))
        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({"message": "Animal deleted successfully!"})
    except Error as e:
        return jsonify({"error": str(e)}), 500

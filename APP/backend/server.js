// server.js
const express = require('express');
const multer = require('multer');
const bcrypt = require('bcrypt');
const mysql = require('mysql2/promise');
const cors = require('cors');
const path = require('path');

const app = express();
const PORT = 5000;

// Middleware
app.use(cors());
app.use(express.json());
app.use('/uploads', express.static(path.join(__dirname, 'uploads')));

// MySQL connection
const db = mysql.createPool({
  host: 'localhost',
  user: 'root',       // update as per your MySQL config
  password: 'password',       // update as per your MySQL config
  database: 'cattle_health'
});

// Multer setup for profile pictures
const storage = multer.diskStorage({
  destination: (req, file, cb) => cb(null, 'uploads/'),
  filename: (req, file, cb) => {
    const ext = path.extname(file.originalname);
    const name = Date.now() + '-' + Math.round(Math.random() * 1E9) + ext;
    cb(null, name);
  }
});
const upload = multer({ storage });

// ------------------- ROUTES -------------------

// Signup
app.post('/signup', upload.single('profile_pic'), async (req, res) => {
  try {
    const { username, email, role, location, password } = req.body;
    if (!username || !email || !role || !password) {
      return res.status(400).json({ message: 'All required fields must be filled' });
    }

    // Check if user exists
    const [existing] = await db.query('SELECT * FROM users WHERE username=? OR email=?', [username, email]);
    if (existing.length > 0) {
      return res.status(400).json({ message: 'Username or Email already exists' });
    }

    const hashedPassword = await bcrypt.hash(password, 10);
    const profile_pic = req.file ? req.file.filename : null;

    await db.query(
      'INSERT INTO users (username, email, role, location, profile_pic, password) VALUES (?, ?, ?, ?, ?, ?)',
      [username, email, role, location, profile_pic, hashedPassword]
    );

    res.json({ message: 'Signup successful!' });
  } catch (err) {
    console.error(err);
    res.status(500).json({ message: 'Server error' });
  }
});

// Login
app.post('/login', async (req, res) => {
  try {
    const { identifier, password } = req.body;
    if (!identifier || !password) return res.status(400).json({ message: 'All fields required' });

    const [users] = await db.query('SELECT * FROM users WHERE username=? OR email=?', [identifier, identifier]);
    if (users.length === 0) return res.status(400).json({ message: 'User not found' });

    const user = users[0];
    const match = await bcrypt.compare(password, user.password);
    if (!match) return res.status(400).json({ message: 'Incorrect password' });

    // Exclude password before sending
    const { password: pw, ...userData } = user;
    res.json({ message: 'Login successful', user: userData });
  } catch (err) {
    console.error(err);
    res.status(500).json({ message: 'Server error' });
  }
});

// Start server
app.listen(PORT, () => {
  console.log(`Server running at http://localhost:${PORT}`);
});

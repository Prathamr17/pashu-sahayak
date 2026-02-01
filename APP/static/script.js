// --------- DOM References ---------
const loginTab = document.getElementById('loginTab');
const signupTab = document.getElementById('signupTab');
const loginBox = document.getElementById('loginFormBox');
const signupBox = document.getElementById('signupFormBox');
const indicator = document.querySelector('.tab-indicator');
const themeBtn = document.getElementById('theme-toggle');

const loginForm = document.getElementById('loginForm');
const signupForm = document.getElementById('signupForm');
const loginMessage = document.getElementById('loginMessage');
const signupMessage = document.getElementById('signupMessage');
const signupPass = document.getElementById('signupPass');
const confirmPass = document.getElementById('confirmPass');
const locationInput = document.getElementById('location');

// --------- Tab Toggle Logic ---------
function showLogin() {
  loginBox.style.display = 'block';
  signupBox.style.display = 'none';
  loginTab.classList.add('active');
  signupTab.classList.remove('active');
  indicator.style.left = '0';
}

function showSignup() {
  loginBox.style.display = 'none';
  signupBox.style.display = 'block';
  signupTab.classList.add('active');
  loginTab.classList.remove('active');
  indicator.style.left = '50%';
}

// Initialize tabs
showLogin();
loginTab?.addEventListener('click', (e) => { e.preventDefault(); showLogin(); });
signupTab?.addEventListener('click', (e) => { e.preventDefault(); showSignup(); });

// --------- Theme Toggle ---------
themeBtn?.addEventListener('click', () => {
  document.body.classList.toggle('dark');
  themeBtn.textContent = document.body.classList.contains('dark') ? '🌙' : '🌞';
});

// --------- Password Match Check ---------
confirmPass?.addEventListener('input', function () {
  if (!signupPass) return;
  const msg = document.getElementById('matchMessage');
  if (!msg) return;
  if (this.value !== signupPass.value) {
    msg.textContent = "Passwords do not match ❌";
    msg.style.color = "red";
  } else {
    msg.textContent = "Passwords match ✅";
    msg.style.color = "green";
  }
});

// --------- Signup AJAX ---------
signupForm?.addEventListener('submit', async (e) => {
  e.preventDefault();
  const pw = signupPass.value;
  const conf = confirmPass.value;

  if (pw !== conf) {
    signupMessage.textContent = 'Passwords do not match';
    signupMessage.style.color = 'red';
    return;
  }

  const formData = new FormData(signupForm);
  const signupData = {
    username: formData.get('username'),
    email: formData.get('email'),
    role: formData.get('role'),
    location: formData.get('location'),
    password: pw
  };

  try {
    const res = await fetch('/signup', { 
      method: 'POST', 
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(signupData)
    });
    const data = await res.json();
    signupMessage.textContent = data.message || 'Server error';
    signupMessage.style.color = data.success ? 'green' : 'red';
  } catch (err) {
    console.error(err);
    signupMessage.textContent = 'Network error';
    signupMessage.style.color = 'red';
  }
});

// --------- Login AJAX ---------
loginForm?.addEventListener('submit', async (e) => {
  e.preventDefault();
  const username = document.getElementById('loginUsername').value;
  const password = document.getElementById('loginPass').value;

  loginMessage.textContent = 'Logging in...';
  loginMessage.style.color = 'black';

  try {
    const res = await fetch('/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    });

    const data = await res.json();

    if (data.success) {
      loginMessage.textContent = 'Login successful! Redirecting...';
      loginMessage.style.color = 'green';
      // Redirect to dashboard
      window.location.href = data.redirect;
    } else {
      loginMessage.textContent = data.error || 'Login failed';
      loginMessage.style.color = 'red';
    }
  } catch (err) {
    console.error(err);
    loginMessage.textContent = 'Network error';
    loginMessage.style.color = 'red';
  }
});

// --------- Auto Location ---------
if (navigator.geolocation && locationInput) {
  navigator.geolocation.getCurrentPosition(pos => {
    locationInput.value = `Lat: ${pos.coords.latitude.toFixed(2)}, Lon: ${pos.coords.longitude.toFixed(2)}`;
  });
}

// --------- Password Toggle ---------
function togglePassword(id) {
  const input = document.getElementById(id);
  if (input) input.type = input.type === 'password' ? 'text' : 'password';
}



// // Form toggle logic
// // Switch tabs
// // function showForm(formId) {
// //   document.querySelectorAll('.form-box').forEach(f => f.classList.remove('active'));
// //   document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
// //   document.getElementById(formId).classList.add('active');
// //   event.target.classList.add('active');
// // }
// // defensive DOM lookups
// const loginTab = document.getElementById('loginTab');
// const signupTab = document.getElementById('signupTab');
// const loginBox = document.getElementById('loginFormBox');
// const signupBox = document.getElementById('signupFormBox');
// const indicator = document.querySelector('.tab-indicator');
// const themeBtn = document.getElementById('theme-toggle');

// // guard: if anything missing, stop gracefully
// if (!loginTab || !signupTab || !loginBox || !signupBox || !indicator) {
//   console.error('Tab toggle initialization failed: missing elements');
// } else {
//   // show-login by default
//   function showLogin() {
//     loginBox.style.display = 'block';
//     signupBox.style.display = 'none';
//     loginTab.classList.add('active');
//     signupTab.classList.remove('active');
//     loginTab.setAttribute('aria-selected','true');
//     signupTab.setAttribute('aria-selected','false');
//     indicator.style.left = '0';
//   }

//   function showSignup() {
//     loginBox.style.display = 'none';
//     signupBox.style.display = 'block';
//     signupTab.classList.add('active');
//     loginTab.classList.remove('active');
//     signupTab.setAttribute('aria-selected','true');
//     loginTab.setAttribute('aria-selected','false');
//     indicator.style.left = '50%';
//   }

//   // initial
//   showLogin();

//   // attach listeners
//   loginTab.addEventListener('click', (e) => {
//     e.preventDefault();
//     showLogin();
//   });

//   signupTab.addEventListener('click', (e) => {
//     e.preventDefault();
//     showSignup();
//   });
// }

// // theme toggle (defensive)
// if (themeBtn) {
//   themeBtn.addEventListener('click', () => {
//     document.body.classList.toggle('dark');
//     themeBtn.textContent = document.body.classList.contains('dark') ? '🌙' : '🌞';
//   });
// }

// // Add extra defensive check to avoid blank form when forms are hidden by other CSS:
// window.addEventListener('load', () => {
//   if (loginBox && signupBox) {
//     // ensure exactly one is visible
//     const loginVisible = getComputedStyle(loginBox).display !== 'none';
//     const signupVisible = getComputedStyle(signupBox).display !== 'none';
//     if (!loginVisible && !signupVisible) {
//       // fallback: show login
//       loginBox.style.display = 'block';
//       signupBox.style.display = 'none';
//       if (indicator) indicator.style.left = '0';
//     }
//   }
// });



// // Switch tabs
// function showForm(formId, btn) {
//   document.querySelectorAll('.form-box').forEach(f => f.classList.remove('active'));
//   document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
//   document.getElementById(formId).classList.add('active');
//   btn.classList.add('active');

//   const indicator = document.querySelector('.tab-indicator');
//   if (indicator) indicator.style.left = formId === 'signup' ? '50%' : '0';
// }

// // Tab buttons
// document.querySelectorAll('.tab-btn').forEach(btn => {
//   btn.addEventListener('click', () => showForm(btn.dataset.form, btn));
// });

// // Password toggle
// function togglePassword(id) {
//   const input = document.getElementById(id);
//   input.type = input.type === 'password' ? 'text' : 'password';
// }

// const API_URL = 'http://localhost:5000/api'; // your backend base URL


// // Signup
// const signupForm = document.getElementById('signupForm');
// signupForm.addEventListener('submit', async (e) => {
//   e.preventDefault();
//   const pw = document.getElementById('signupPass').value;
//   const conf = document.getElementById('confirmPass').value;
//   if (pw !== conf) {
//     document.getElementById('signupMessage').textContent = 'Passwords do not match';
//     return;
//   }

//   const formData = new FormData(signupForm);
//   try {
//     const res = await fetch('http://localhost:8080/signup', {
//       method: 'POST',
//       body: formData
//     });
//     const data = await res.json();
//     document.getElementById('signupMessage').textContent = data.message || 'Server error';
//   } catch (err) {
//     console.error(err);
//     document.getElementById('signupMessage').textContent = 'Network error';
//   }
// });

// // Login
// const loginForm = document.getElementById('loginForm');
// loginForm.addEventListener('submit', async (e) => {
//   e.preventDefault();
//   const identifier = loginForm.querySelector('input[name="identifier"]').value;
//   const password = document.getElementById('loginPass').value;

//   try {
//     const res = await fetch('/login', {
//       method: 'POST',
//       headers: { 'Content-Type': 'application/json' },
//       body: JSON.stringify({ identifier, password })
//     });
//     const data = await res.json();
//     document.getElementById('loginMessage').textContent = data.message || 'Server error';

//     if (res.ok) {
//       // ✅ Save user in localStorage
//       localStorage.setItem('user', JSON.stringify(data.user));

//       // ✅ ROUTE TO PERSONALIZED DASHBOARD
//       // Adds user's unique info (like username or id) to the URL query
//       window.location.href = `dashboard?user=${encodeURIComponent(data.user.name || data.user.email || data.user.id)}`;
//     }
//   } catch (err) {
//     console.error(err);
//     document.getElementById('loginMessage').textContent = 'Network error';
//   }
// });
// // const loginForm = document.getElementById('loginForm');
// // loginForm.addEventListener('submit', async (e) => {
// //   e.preventDefault();
// //   const identifier = loginForm.querySelector('input[name="identifier"]').value;
// //   const password = document.getElementById('loginPass').value;

// //   try {
// //     const res = await fetch('http://localhost:3000/login', {
// //       method: 'POST',
// //       headers: { 'Content-Type': 'application/json' },
// //       body: JSON.stringify({ identifier, password })
// //     });
// //     const data = await res.json();
// //     document.getElementById('loginMessage').textContent = data.message || 'Server error';
// //     if (res.ok) {
// //       localStorage.setItem('user', JSON.stringify(data.user));
// //       window.location.href = 'dashboard.html';
// //     }
// //   } catch (err) {
// //     console.error(err);
// //     document.getElementById('loginMessage').textContent = 'Network error';
// //   }
// // });

// // Confirm password live check
// const signupPass = document.getElementById('signupPass');
// const confirmPass = document.getElementById('confirmPass');
// if (confirmPass) {
//   confirmPass.addEventListener('input', function () {
//     const pass = signupPass.value;
//     const confirm = this.value;
//     const msg = document.getElementById('matchMessage');
//     if (!msg) return;
//     if (confirm !== pass) {
//       msg.textContent = "Passwords do not match ❌";
//       msg.style.color = "red";
//     } else {
//       msg.textContent = "Passwords match ✅";
//       msg.style.color = "green";
//     }
//   });
// }

// // Theme toggle
// // const themeBtn = document.getElementById('theme-toggle');
// // themeBtn.addEventListener('click', function () {
// //   document.body.classList.toggle('dark');
// //   themeBtn.textContent = document.body.classList.contains('dark') ? "🌙" : "🌞";
// // });

// // Auto location
// const locationInput = document.getElementById('location');
// if (navigator.geolocation && locationInput) {
//   navigator.geolocation.getCurrentPosition(pos => {
//     locationInput.value = `Lat: ${pos.coords.latitude.toFixed(2)}, Lon: ${pos.coords.longitude.toFixed(2)}`;
//   });
// }

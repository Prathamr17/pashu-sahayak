document.addEventListener('DOMContentLoaded', () => {
  const loginTab = document.getElementById('loginTab');
  const signupTab = document.getElementById('signupTab');
  const loginBox = document.getElementById('loginFormBox');
  const signupBox = document.getElementById('signupFormBox');
  const indicator = document.querySelector('.tab-indicator');
  const themeBtn = document.getElementById('theme-toggle');

  // Tab toggle
  function showLogin() { loginBox.style.display='block'; signupBox.style.display='none'; indicator.style.left='0'; }
  function showSignup() { loginBox.style.display='none'; signupBox.style.display='block'; indicator.style.left='50%'; }
  showLogin();
  loginTab?.addEventListener('click', e=>{ e.preventDefault(); showLogin(); });
  signupTab?.addEventListener('click', e=>{ e.preventDefault(); showSignup(); });

  // Theme
  themeBtn?.addEventListener('click', ()=>{ document.body.classList.toggle('dark'); themeBtn.textContent = document.body.classList.contains('dark')?'🌙':'🌞'; });

  // Password match
  const signupPass = document.getElementById('signupPass');
  const confirmPass = document.getElementById('confirmPass');
  confirmPass?.addEventListener('input', function(){
    const msg = document.getElementById('matchMessage');
    if(!msg) return;
    msg.textContent = (this.value !== signupPass.value) ? "Passwords do not match ❌" : "Passwords match ✅";
    msg.style.color = (this.value !== signupPass.value) ? "red" : "green";
  });

  // Signup AJAX
  const signupForm = document.getElementById('signupForm');
  signupForm?.addEventListener('submit', async (e)=>{
    e.preventDefault();
    if(signupPass.value !== confirmPass.value) return;
    const formData = new FormData(signupForm);
    try {
      const res = await fetch('/signup', {method:'POST', body:formData});
      const data = await res.json();
      const msgEl = document.getElementById('signupMessage');
      msgEl.textContent = data.message || 'Server error';
      msgEl.style.color = data.success?'green':'red';
    } catch(err){ console.error(err); document.getElementById('signupMessage').textContent='Network error'; }
  });

  // Login AJAX
  const loginForm = document.getElementById('loginForm');
  loginForm?.addEventListener('submit', async (e)=>{
    e.preventDefault();
    const username = document.getElementById('loginUsername').value;
    const password = document.getElementById('loginPass').value;
    const msgEl = document.getElementById('loginMessage');
    msgEl.textContent = 'Logging in...'; msgEl.style.color='black';

    try {
      const res = await fetch('/login', {
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body: JSON.stringify({username,password})
      });
      const data = await res.json();
      if(data.success){
        msgEl.textContent='Login successful! Redirecting...'; msgEl.style.color='green';
        localStorage.setItem('user', JSON.stringify(data.user));
        window.location.href = data.redirect;
      } else {
        msgEl.textContent=data.error||'Login failed'; msgEl.style.color='red';
      }
    } catch(err){ console.error(err); msgEl.textContent='Network error'; msgEl.style.color='red'; }
  });
});

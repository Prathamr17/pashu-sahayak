document.addEventListener('DOMContentLoaded', async () => {
  // Theme Toggle
  const themeToggle = document.getElementById('theme-toggle');
  const savedTheme = localStorage.getItem('theme') || 'light';
  applyTheme(savedTheme);

  themeToggle.addEventListener('click', () => {
    const newTheme = document.body.classList.contains('dark') ? 'light' : 'dark';
    applyTheme(newTheme);
    localStorage.setItem('theme', newTheme);
  });

  function applyTheme(theme) {
    if (theme === 'dark') { document.body.classList.add('dark'); themeToggle.textContent='🌙'; }
    else { document.body.classList.remove('dark'); themeToggle.textContent='🌞'; }
  }

  // Profile Menu Toggle
  const profileBtn = document.getElementById('profileMenuBtn');
  const profileMenu = document.getElementById('profileMenu');
  
  if (profileBtn && profileMenu) {
    profileBtn.addEventListener('click', e => {
      e.stopPropagation();
      profileMenu.classList.toggle('hidden');
    });

    document.addEventListener('click', e => {
      if (!profileMenu.contains(e.target) && !profileBtn.contains(e.target)) profileMenu.classList.add('hidden');
    });
  }

  // Load Dashboard Data from Server
  try {
    const res = await fetch('/dashboard_data');
    const data = await res.json();

    if (!res.ok || data.error) {
      console.error(data.error || 'Failed to fetch dashboard data');
      return;
    }

    // 🧮 Update Status
    console.log('Dashboard data:', data);
    document.getElementById('totalAnimals').textContent = data.stats.total || 0;
    document.getElementById('healthyCount').textContent = data.stats.healthy || 0;
    document.getElementById('needsVax').textContent = data.stats.needs_vaccine || 0;

    // 🕓 Update Recent Activity
    const recentList = document.getElementById('recentList');
    recentList.innerHTML = '';

    if (!data.recent || data.recent.length === 0) {
      recentList.innerHTML = '<li class="muted">No activity yet — add animals</li>';
    } else {
      data.recent.forEach(a => {
        const li = document.createElement('li');
        li.innerHTML = `
          <img src="${a.photo || '/static/images/default.png'}" 
               alt="${a.name}" 
               class="small-thumb">
          <div>
            <strong>${a.name}</strong> (${a.type}) — <em>${a.health}</em>
          </div>
        `;
        recentList.appendChild(li);
      });
    }
  } catch (err) {
    console.error('Error loading dashboard data:', err);
  }
});

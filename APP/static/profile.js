document.addEventListener('DOMContentLoaded', async () => {
  try {
    const response = await fetch('/api/profile', {
      credentials: 'include' // ✅ include Flask session cookie
    });
    if (!response.ok) throw new Error('Failed to fetch profile');
    const user = await response.json();

    // ✅ Populate fields
    document.getElementById('profileName').textContent = user.name;
    document.getElementById('profileEmail').textContent = 'Email: ' + user.email;
    document.getElementById('profileRole').textContent = 'Role: ' + user.role;
    document.getElementById('profileAddress').textContent = user.address;
    document.getElementById('profileID').textContent = user.id;
    document.getElementById('profilePhone').textContent = user.phone;
    document.getElementById('profileJoined').textContent = user.joined;
    document.getElementById('profileAvatar').src = user.profile_pic;

  } catch (err) {
    console.error(err);
    alert('Not logged in, redirecting...');
    window.location.href = '/login';
  }

  // ✅ Handle profile pic upload
  const profilePicInput = document.getElementById('profilePicInput');
  profilePicInput.addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('profile_pic', file);

    const uploadRes = await fetch('/upload_profile_pic', {
      method: 'POST',
      body: formData,
      credentials: 'include' // ✅ again — so Flask knows who’s uploading
    });
    const result = await uploadRes.json();

    if (result.success) {
      document.getElementById('profileAvatar').src = result.profile_pic;
      alert('Profile picture updated successfully!');
    } else {
      alert(result.error || 'Upload failed.');
    }
  });
});

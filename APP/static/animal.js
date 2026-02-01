document.addEventListener('DOMContentLoaded', () => {
  const addAnimalBtn = document.getElementById('addAnimalBtn');
  const cancelModal = document.getElementById('cancelModal');
  const animalModal = document.getElementById('animalModal');
  const animalForm = document.getElementById('animalForm');
  const animalTable = document.querySelector('#animalTable tbody');

  

  // ---------- Modal Toggle ----------
  addAnimalBtn.addEventListener('click', () => {
    animalModal.classList.remove('hidden');
  });
  cancelModal.addEventListener('click', () => {
    animalModal.classList.add('hidden');
  });

  /// ---------- Add Animal ----------
animalForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const formData = new FormData();
  formData.append('name', document.getElementById('aName').value);
  formData.append('type', document.getElementById('aType').value);
  formData.append('age', document.getElementById('aAge').value);
  formData.append('health', document.getElementById('aHealth').value);
  formData.append('photo', document.getElementById('aPhoto').files[0]);

  // Fixed URL to match Flask route
  const res = await fetch('/add_animals', { method: 'POST', body: formData });
  const result = await res.json();
  alert(result.message || result.error);

  if (res.ok) {
    animalForm.reset();
    animalModal.classList.add('hidden');
    loadAnimals();
  }
});


  // ---------- Load Animals ----------
  async function loadAnimals() {
    const res = await fetch('/get_animals');
    const animals = await res.json();
    animalTable.innerHTML = '';

    if (!Array.isArray(animals)) {
      animalTable.innerHTML = '<tr><td colspan="7">Error loading data</td></tr>';
      return;
    }

    animals.forEach((a, i) => {
      const row = document.createElement('tr');
      row.innerHTML = `
        <td>${i + 1}</td>
        <td><img src="${a.photo || '/static/images/default.png'}" style="width:50px;height:50px;border-radius:5px;"></td>
        <td>${a.name}</td>
        <td>${a.type}</td>
        <td>${a.age}</td>
        <td>${a.health}</td>
        <td><button class="btn danger" onclick="deleteAnimal(${a.id})">Delete</button></td>
      `;
      animalTable.appendChild(row);
    });
  }

  // ---------- Delete Animal ----------
  window.deleteAnimal = async (id) => {
    if (!confirm('Are you sure you want to delete this animal?')) return;
    try {
      const res = await fetch(`/api/animals/${id}`, { method: 'DELETE' });
      const result = await res.json();
      if (res.ok) {
        alert(result.message || 'Animal deleted successfully!');
        loadAnimals();
      } else {
        alert(result.error || result.message || 'Failed to delete animal');
      }
    } catch (err) {
      console.error('Delete error:', err);
      alert('Network error while deleting animal');
    }
  };

  // ---------- Init ----------
  loadAnimals();
});

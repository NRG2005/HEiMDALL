const profiles = {
    data: [],

    async updateAccountInfo() {
        try {
            const response = await fetch('/api/current-user');
            if (response.ok) {
                const { username } = await response.json();
                const initial = username.charAt(0).toUpperCase();
                document.querySelector('.account-initial').textContent = initial;
                document.querySelector('.account-name').textContent = username;
            }
        } catch (error) {
            console.error('Error fetching account info:', error);
        }
    },

    async init() {
        // Load profiles from backend
        try {
            const response = await fetch('/api/profiles');
            if (response.ok) {
                const data = await response.json();
                this.data = data.profiles;
            }
        } catch (error) {
            console.error('Error loading profiles:', error);
            // Fallback to default profiles if loading fails
            this.data = [
                { id: 1, name: 'Vero', image: 'https://placehold.co/160x160/e50914/white?text=V' },
                { id: 2, name: 'Kids', image: 'https://placehold.co/160x160/3498db/white?text=K' },
                { id: 3, name: 'Guest', image: 'https://placehold.co/160x160/2ecc71/white?text=G' }
            ];
        }
        
        await this.updateAccountInfo();
        this.render();
        this.setupEventListeners();
    },

    async save() {
        try {
            await fetch('/api/profiles', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ profiles: this.data })
            });
        } catch (error) {
            console.error('Error saving profiles:', error);
        }
    },

    render() {
        const grid = document.querySelector('.profile-grid');
        const isEditing = document.body.classList.contains('editing-mode');
        
        // Clear existing profiles
        grid.innerHTML = '';

        // Render existing profiles
        this.data.forEach(profile => {
            const profileEl = document.createElement('div');
            profileEl.className = 'group flex flex-col items-center cursor-pointer relative';
            profileEl.innerHTML = `
                <div class="w-32 h-32 md:w-40 md:h-40 rounded-md overflow-hidden border-4 border-transparent group-hover:border-white transition-all duration-200 transform group-hover:scale-110">
                    <img src="${profile.image}" alt="${profile.name}" class="w-full h-full object-cover">
                </div>
                <span class="mt-4 text-lg text-gray-400 group-hover:text-white transition-colors duration-200">${profile.name}</span>
                ${isEditing ? `
                    <button class="delete-profile absolute -top-2 -right-2 bg-brand-red text-white rounded-full w-8 h-8 flex items-center justify-center hover:bg-red-700 transition-colors duration-200" data-id="${profile.id}">
                        ×
                    </button>
                ` : ''}
            `;

            if (!isEditing) {
                profileEl.addEventListener('click', () => {
                    localStorage.setItem('vstream-current-profile', profile.name);
                    localStorage.setItem('vstream-current-profile', JSON.stringify(profile));
                    window.location.href = 'index.html';
                });
            }

            grid.appendChild(profileEl);
        });

        // Add the "Add Profile" button if we're not at max capacity (8 profiles)
        if (this.data.length < 8) {
            const addProfileEl = document.createElement('div');
            addProfileEl.className = 'group flex flex-col items-center cursor-pointer';
            addProfileEl.innerHTML = `
                <div class="w-32 h-32 md:w-40 md:h-40 rounded-md bg-brand-gray group-hover:bg-brand-light-gray flex items-center justify-center border-4 border-transparent group-hover:border-white transition-all duration-200 transform group-hover:scale-110">
                    <svg xmlns="http://www.w3.org/2000/svg" class="h-16 w-16 text-gray-500 group-hover:text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                        <path stroke-linecap="round" stroke-linejoin="round" d="M12 4v16m8-8H4" />
                    </svg>
                </div>
                <span class="mt-4 text-lg text-gray-400 group-hover:text-white transition-colors duration-200">Add Profile</span>
            `;

            addProfileEl.addEventListener('click', () => this.addProfile());
            grid.appendChild(addProfileEl);
        }
    },

    setupEventListeners() {
        const manageBtn = document.querySelector('.manage-profiles-btn');
        manageBtn.addEventListener('click', () => {
            document.body.classList.toggle('editing-mode');
            manageBtn.textContent = document.body.classList.contains('editing-mode') ? 'Done' : 'Manage Profiles';
            this.render();
        });

        // Event delegation for delete buttons
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('delete-profile')) {
                const id = parseInt(e.target.dataset.id);
                this.deleteProfile(id);
            }
        });
    },

    async addProfile() {
        if (this.data.length >= 8) return;

        const name = prompt('Enter profile name:');
        if (!name) return;

        const initial = name.charAt(0).toUpperCase();
        const colors = ['e50914', '3498db', '2ecc71', 'f1c40f', '9b59b6', 'e67e22', '1abc9c', 'd35400'];
        const color = colors[this.data.length % colors.length];

        const newProfile = {
            id: Date.now(),
            name,
            image: `https://placehold.co/160x160/${color}/white?text=${initial}`
        };

        this.data.push(newProfile);
        await this.save();
        this.render();
    },

    async deleteProfile(id) {
        if (!confirm('Are you sure you want to delete this profile?')) return;
        
        // Find the profile name before deleting
        const profileToDelete = this.data.find(profile => profile.id === id);
        
        if (profileToDelete) {
            // Delete watchlist data for this profile
            try {
                await fetch(`/api/watchlist/profile/${encodeURIComponent(profileToDelete.name)}`, {
                    method: 'DELETE'
                });
            } catch (error) {
                console.error('Error deleting profile watchlist:', error);
            }
        }
        
        this.data = this.data.filter(profile => profile.id !== id);
        await this.save();
        this.render();
    }
};

// Initialize when the page loads
document.addEventListener('DOMContentLoaded', () => profiles.init());
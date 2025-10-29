document.addEventListener('DOMContentLoaded', () => {
    
    // --- Existing Mobile Menu Logic ---
    const menuButton = document.getElementById('mobile-menu-button');
    const mobileMenu = document.getElementById('mobile-menu');

    if (menuButton && mobileMenu) {
        menuButton.addEventListener('click', () => {
            mobileMenu.classList.toggle('hidden');
        });
    }

    // Set navbar profile image from localStorage (vstream-current-profile)
    const setNavbarProfileImage = () => {
        const img = document.getElementById('nav-profile-img');
        if (!img) return;

        const raw = localStorage.getItem('vstream-current-profile');
        if (!raw) return;

        try {
            const profile = JSON.parse(raw);
            if (profile && profile.image) {
                img.src = profile.image;
                return;
            }
        } catch (e) {
            // not JSON — fall through to treat as plain name
        }

        // fallback: if stored value is just a name string
        const name = raw;
        if (typeof name === 'string' && name.length > 0) {
            const initial = name.charAt(0).toUpperCase();
            img.src = `https://placehold.co/40x40/e50914/white?text=${initial}`;
        }
    };

    setNavbarProfileImage();

    // --- UPDATED: Function to build a movie/tv card ---
    // We now accept 'mediaType' to build the correct link
    const createMediaCard = (item, mediaType) => {
        if (!item.poster_path) return ''; // Skip items without a poster

        const posterUrl = `https://image.tmdb.org/t/p/w500${item.poster_path}`;
        // Use 'movie' or 'tv' to build the correct watch URL
        const watchUrl = `/watch/${mediaType}/${item.id}`; 
        const title = item.title || item.name; // 'title' for movies, 'name' for TV

        return `
            <a href="${watchUrl}" class="flex-shrink-0 w-poster-w h-poster-h rounded-lg shadow-lg transform hover:scale-105 hover:z-10 transition-transform duration-300 cursor-pointer">
                <img src="${posterUrl}" alt="${title}" class="w-full h-full object-cover rounded-lg">
            </a>
        `;
    };

    // --- UPDATED: Function to fetch data and build a carousel ---
    // We now pass 'mediaType' to the card builder
    const fetchAndBuildCarousel = async (apiEndpoint, containerId, mediaType) => {
        const container = document.getElementById(containerId);
        if (!container) return;

        try {
            const response = await fetch(apiEndpoint);
            if (!response.ok) {
                if (response.status === 401) {
                    window.location.href = '/login.html';
                    return;
                }
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            const items = await response.json();

            container.innerHTML = '';
            
            // Populate carousel
            items.forEach(item => {
                container.innerHTML += createMediaCard(item, mediaType);
            });
            
            // Return first item for the hero section
            return items[0]; 

        } catch (error) {
            console.error(`Error fetching ${apiEndpoint}:`, error);
            container.innerHTML = '<p class="text-gray-400">Could not load titles.</p>';
        }
    };

    // --- UPDATED: Function to update the Hero section ---
    // Now also accepts mediaType
    const updateHero = (item, mediaType) => {
        if (!item || !item.backdrop_path) return;

        const bgImage = document.getElementById('hero-bg-image');
        const titleEl = document.getElementById('hero-title');
        const description = document.getElementById('hero-description');
        const playLink = document.getElementById('hero-play-link');
        const infoLink = document.getElementById('hero-info-link');

        const backdropUrl = `https://image.tmdb.org/t/p/original${item.backdrop_path}`;
        const watchUrl = `/watch/${mediaType}/${item.id}`;
        const title = item.title || item.name; // Use title or name

        bgImage.src = backdropUrl;
        titleEl.textContent = title;
        description.textContent = item.overview;
        playLink.href = watchUrl;
        infoLink.href = watchUrl; // TODO: Link to a details page later
    };

    // --- UPDATED: Load all content when the page is ready ---
    const loadBrowseContent = async () => {
        // Fetch trending movies and use the first one for the hero
        const firstTrendingMovie = await fetchAndBuildCarousel(
            '/api/movies/trending', 
            'carousel-trending-movies', // Updated ID
            'movie' // mediaType
        );
        
        if (firstTrendingMovie) {
            updateHero(firstTrendingMovie, 'movie'); // Pass mediaType
        }

        // Fetch other movie carousels
        fetchAndBuildCarousel('/api/movies/top-rated', 'carousel-top-rated-movies', 'movie');
        fetchAndBuildCarousel('/api/movies/popular', 'carousel-popular-movies', 'movie');

        // --- NEW: Fetch TV carousels ---
        fetchAndBuildCarousel('/api/tv/trending', 'carousel-trending-tv', 'tv');
        fetchAndBuildCarousel('/api/tv/top-rated', 'carousel-top-rated-tv', 'tv');
        fetchAndBuildCarousel('/api/tv/popular', 'carousel-popular-tv', 'tv');
    };

    // Run the function to load all content
    loadBrowseContent();
});
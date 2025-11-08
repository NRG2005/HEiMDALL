document.addEventListener('DOMContentLoaded', () => {
    const typeSelect = document.getElementById('filter-type');
    const genreSelect = document.getElementById('filter-genre');
    const yearSelect = document.getElementById('filter-year');
    const filterButton = document.getElementById('filter-button');
    const resultsGrid = document.getElementById('discover-results-grid');

    // --- We need this function again (copied from app.js) ---
    // (Ideally, this would be in a shared utils.js file)
    const createMediaCard = (item, mediaType) => {
        if (!item.poster_path) return ''; 
        const posterUrl = `https://image.tmdb.org/t/p/w500${item.poster_path}`;
        // Link to details page instead of direct player
        const detailsUrl = `/details/${mediaType}/${item.id}`; 
        const title = item.title || item.name; 

        return `
            <a href="${detailsUrl}" class="flex-shrink-0 w-poster-w h-poster-h rounded-lg shadow-lg transform hover:scale-105 hover:z-10 transition-transform duration-300 cursor-pointer">
                <img src="${posterUrl}" alt="${title}" class="w-full h-full object-cover rounded-lg">
            </a>
        `;
    };

    // --- Populate Year Filter ---
    const populateYears = () => {
        const currentYear = new Date().getFullYear();
        for (let year = currentYear; year >= 1900; year--) {
            const option = document.createElement('option');
            option.value = year;
            option.textContent = year;
            yearSelect.appendChild(option);
        }
    };

    // --- Populate Genre Filter ---
    const populateGenres = async () => {
        const mediaType = typeSelect.value;
        try {
            const response = await fetch(`/api/genres/${mediaType}`);
            if (!response.ok) throw new Error('Failed to fetch genres');
            
            const genres = await response.json();
            
            // Clear existing options (except "All Genres")
            genreSelect.innerHTML = '<option value="">All Genres</option>'; 
            
            genres.forEach(genre => {
                const option = document.createElement('option');
                option.value = genre.id;
                option.textContent = genre.name;
                genreSelect.appendChild(option);
            });
        } catch (error) {
            console.error('Error populating genres:', error);
        }
    };

    // --- Perform the Discover Search ---
    const performDiscoverSearch = async () => {
        const type = typeSelect.value;
        const genre = genreSelect.value;
        const year = yearSelect.value;

        // Build the query string
        const params = new URLSearchParams({
            type: type,
            sort: 'popularity.desc'
        });
        if (genre) params.append('genre', genre);
        if (year) params.append('year', year);

        resultsGrid.innerHTML = '<p class="col-span-full text-center">Loading...</p>';

        try {
            const response = await fetch(`/api/discover?${params.toString()}`);
            if (!response.ok) throw new Error('Search failed');

            const results = await response.json();
            resultsGrid.innerHTML = ''; // Clear loading message

            if (results.length === 0) {
                resultsGrid.innerHTML = '<p class="col-span-full text-center">No results found for these filters.</p>';
                return;
            }

            results.forEach(item => {
                resultsGrid.innerHTML += createMediaCard(item, type);
            });

        } catch (error) {
            console.error('Error performing discover search:', error);
            resultsGrid.innerHTML = '<p class="col-span-full text-center">Error loading results.</p>';
        }
    };

    // --- Event Listeners ---
    typeSelect.addEventListener('change', populateGenres); // Update genres when type changes
    filterButton.addEventListener('click', performDiscoverSearch);

    // --- Initial Page Load ---
    populateYears();
    populateGenres(); // Populate genres for the default type (movies)
    performDiscoverSearch(); // Perform an initial search on page load
});
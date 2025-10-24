document.addEventListener('DOMContentLoaded', () => {
    const menuButton = document.getElementById('mobile-menu-button');
    const mobileMenu = document.getElementById('mobile-menu');

    if (menuButton && mobileMenu) {
        menuButton.addEventListener('click', () => {
            mobileMenu.classList.toggle('hidden');
        });
    }

    // Simple hover effect for carousels (example)
    const posters = document.querySelectorAll('.carousel-scrollbar > div');
    posters.forEach(poster => {
        poster.addEventListener('mouseenter', () => {
            // You could add logic here, e.g., show a play button
        });
        poster.addEventListener('mouseleave', () => {
            // Hide the play button
        });
    });
});

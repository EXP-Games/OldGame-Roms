(() => {
    const navigation = document.querySelector('.quick-nav');
    const categoryLinks = [...navigation.querySelectorAll('[data-section]')];
    const activeSection = navigation.querySelector('[aria-current="page"]');
    const header = document.querySelector('.site-header');
    const backToTop = document.getElementById('backToTop');
    const downloadModal = document.getElementById('downloadModal');

    function updateHeaderOffset() {
        document.documentElement.style.setProperty('--catalog-header-offset', `${header.offsetHeight + 12}px`);
    }
    updateHeaderOffset();
    if ('ResizeObserver' in window) new ResizeObserver(updateHeaderOffset).observe(header);

    function redirectLegacySection() {
        const section = /^#section-(\d{2})$/.exec(window.location.hash)?.[1];
        const destination = categoryLinks.find(link => link.dataset.section === section);
        if (destination && destination !== activeSection) {
            const url = new URL(destination.href);
            if (url.origin === window.location.origin) url.search = window.location.search;
            window.location.replace(url.href);
        }
    }
    if (activeSection.getAttribute('href') === './') {
        redirectLegacySection();
        window.addEventListener('hashchange', redirectLegacySection);
    }

    function updateBackToTop() {
        backToTop.classList.toggle('show', window.scrollY > 300);
    }
    updateBackToTop();
    window.addEventListener('scroll', updateBackToTop, { passive: true });
    backToTop.addEventListener('click', () => {
        const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
    });

    document.addEventListener('keydown', event => {
        if (event.defaultPrevented || event.isComposing || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey ||
            event.target.closest?.('input, textarea, select, [contenteditable], [data-catalog-search]') ||
            downloadModal.classList.contains('show')) return;

        const key = event.key.toLowerCase();
        let link;
        if (key === 'arrowleft' || key === 'p') {
            link = document.querySelector('a[rel="prev"]');
        } else if (key === 'arrowright' || key === 'n') {
            link = document.querySelector('a[rel="next"]');
        } else if (/^[1-9]$/.test(key)) {
            link = categoryLinks[Number(key) - 1];
        }
        if (link && link !== activeSection) {
            event.preventDefault();
            window.location.assign(link.href);
        }
    });
})();

(() => {
    'use strict';

    const body = document.body;

    // Tema claro/oscuro persistente.
    const themeButton = document.querySelector('[data-theme-toggle]');
    const savedTheme = localStorage.getItem('lupe-theme');
    if (savedTheme === 'dark') body.dataset.theme = 'dark';

    const syncThemeIcon = () => {
        if (!themeButton) return;
        const dark = body.dataset.theme === 'dark';
        themeButton.innerHTML = dark ? '<i class="bi bi-sun"></i>' : '<i class="bi bi-moon-stars"></i>';
        themeButton.setAttribute('title', dark ? 'Usar modo claro' : 'Usar modo oscuro');
    };
    syncThemeIcon();
    themeButton?.addEventListener('click', () => {
        const next = body.dataset.theme === 'dark' ? 'light' : 'dark';
        body.dataset.theme = next;
        localStorage.setItem('lupe-theme', next);
        syncThemeIcon();
    });

    // Marca automáticamente el enlace activo del navbar.
    const path = window.location.pathname;
    document.querySelectorAll('.navbar a.nav-link[href]').forEach(link => {
        const href = link.getAttribute('href');
        if (href && href !== '#' && (path === href || (href !== '/' && path.startsWith(href)))) {
            link.classList.add('active');
        }
    });

    // Mensajes Django: se convierten en notificaciones que desaparecen solas.
    document.querySelectorAll('[data-auto-dismiss]').forEach(alert => {
        window.setTimeout(() => {
            if (window.bootstrap) bootstrap.Alert.getOrCreateInstance(alert).close();
        }, Number(alert.dataset.autoDismiss || 4500));
    });

    // Confirmación reutilizable para formularios y enlaces peligrosos.
    document.addEventListener('click', event => {
        const target = event.target.closest('[data-confirm]');
        if (!target) return;
        const message = target.dataset.confirm || '¿Confirmar esta acción?';
        if (!window.confirm(message)) event.preventDefault();
    });

    // Stepper genérico de cantidades.
    document.addEventListener('click', event => {
        const btn = event.target.closest('[data-step]');
        if (!btn) return;
        const selector = btn.dataset.target;
        const input = selector ? document.querySelector(selector) : btn.closest('.quantity-stepper')?.querySelector('input');
        if (!input) return;
        const step = Number(btn.dataset.step || 1);
        const min = Number(input.min || 1);
        const max = Number(input.max || 999999);
        const current = Number(input.value || min);
        input.value = Math.min(max, Math.max(min, current + step));
        input.dispatchEvent(new Event('change', { bubbles: true }));
    });

    // Búsqueda local rápida en tablas/listas usando data-search-item.
    document.querySelectorAll('[data-live-search]').forEach(input => {
        const target = document.querySelector(input.dataset.liveSearch);
        if (!target) return;
        const items = [...target.querySelectorAll('[data-search-item]')];
        const filter = () => {
            const term = input.value.trim().toLocaleLowerCase('es');
            items.forEach(item => {
                const text = (item.dataset.searchText || item.textContent).toLocaleLowerCase('es');
                item.classList.toggle('d-none', term && !text.includes(term));
            });
        };
        input.addEventListener('input', filter);
    });

    // Botón volver arriba.
    const back = document.getElementById('backToTop');
    if (back) {
        const toggleBack = () => back.classList.toggle('show', window.scrollY > 350);
        window.addEventListener('scroll', toggleBack, { passive: true });
        toggleBack();
        back.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
    }

    // Evita doble envío accidental en operaciones de negocio.
    document.querySelectorAll('form[data-lock-submit]').forEach(form => {
        form.addEventListener('submit', () => {
            const button = form.querySelector('button[type="submit"]');
            if (!button) return;
            button.disabled = true;
            button.dataset.originalText = button.innerHTML;
            button.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Procesando...';
        });
    });
})();

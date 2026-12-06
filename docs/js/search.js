(() => {
    const search = document.querySelector('[data-catalog-search]');
    const form = search.querySelector('form');
    const input = form.querySelector('input');
    const panel = document.getElementById('catalogSearchPanel');
    const status = panel.querySelector('[role="status"]');
    const results = panel.querySelector('ul');
    const indexUrl = new URL(search.dataset.catalogSearch, document.baseURI);
    let index;
    let revision = 0;

    function words(value) {
        return value.normalize('NFKD').toLowerCase()
            .replace(/\p{M}/gu, '')
            .replace(/精灵宝可梦|宝可梦|神奇宝贝|pok[eé]mon/g, '口袋妖怪')
            .replace(/fc红白机|红白机|\b(?:fc|famicom)\b/g, 'nes')
            .replace(/gba|game\s*boy\s*advance/g, 'gba')
            .replace(/简体(?:中文)?/g, '简中')
            .replace(/繁体(?:中文)?/g, '繁中')
            .match(/[a-z0-9]+|\p{Script=Han}+|[\p{L}\p{N}]/gu) || [];
    }

    function loadIndex() {
        if (!index) {
            index = fetch(indexUrl)
                .then(response => {
                    if (!response.ok) throw new Error('Search index unavailable');
                    return response.json();
                })
                .then(entries => entries.map(entry => {
                    const title = words(entry.title).join('');
                    const terms = [entry.section, entry.platform, entry.alias, ...entry.versions];
                    const searchable = [title, ...terms.map(term => words(term).join(''))];
                    return { ...entry, searchable, titleKey: title };
                }))
                .catch(error => {
                    index = undefined;
                    throw error;
                });
        }
        return index;
    }

    function closeResults() {
        revision++;
        panel.hidden = true;
    }

    function renderResults(matches) {
        const rows = matches.map(entry => {
            const row = document.createElement('li');
            const link = document.createElement('a');
            const title = document.createElement('span');
            const details = document.createElement('span');
            link.href = new URL(entry.url, indexUrl);
            title.textContent = entry.title;
            details.textContent = [entry.section, entry.platform, ...entry.versions].filter(Boolean).join(' · ');
            details.className = 'catalog-search-detail';
            link.append(title, details);
            row.append(link);
            return row;
        });
        results.replaceChildren(...rows);
        results.hidden = rows.length === 0;
        status.textContent = rows.length ? `找到 ${rows.length} 项` : '未找到相关游戏';
    }

    async function updateResults(focusFirst = false) {
        const terms = words(input.value);
        if (!terms.length) {
            closeResults();
            return;
        }

        const request = ++revision;
        panel.hidden = false;
        if (results.hidden) status.textContent = '正在搜索…';
        try {
            const entries = await loadIndex();
            if (request !== revision) return;
            const query = terms.join('');
            const matches = entries.filter(entry => terms.every(term => entry.searchable.some(value => value.includes(term))));
            const rank = entry => entry.titleKey === query ? 0 : entry.titleKey.includes(query) ? 1 : 2;
            matches.sort((a, b) => rank(a) - rank(b));
            renderResults(matches);
            panel.scrollTop = 0;
            if (focusFirst) results.querySelector('a')?.focus();
        } catch {
            if (request !== revision) return;
            results.replaceChildren();
            results.hidden = true;
            status.textContent = '搜索暂时不可用，请重试。';
        }
    }

    form.addEventListener('submit', event => {
        event.preventDefault();
        updateResults(true);
    });
    input.addEventListener('focus', () => updateResults());
    input.addEventListener('input', event => {
        if (!event.isComposing) updateResults();
    });
    input.addEventListener('compositionend', () => updateResults());

    search.addEventListener('keydown', event => {
        if (panel.hidden || event.isComposing) return;
        if (event.key === 'Escape') {
            input.focus();
            closeResults();
        } else if (event.key === 'ArrowDown' && event.target === input && !results.hidden) {
            event.preventDefault();
            results.querySelector('a').focus();
        }
    });

    document.addEventListener('pointerdown', event => {
        if (!search.contains(event.target)) closeResults();
    });
    search.addEventListener('focusout', event => {
        if (event.relatedTarget && !search.contains(event.relatedTarget)) closeResults();
    });
    results.addEventListener('click', event => {
        const link = event.target.closest('a');
        if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        closeResults();
    });

    search.hidden = false;
})();

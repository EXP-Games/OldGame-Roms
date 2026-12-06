(() => {
    const modal = document.getElementById('downloadModal');
    const confirmButton = document.getElementById('confirmButton');
    const params = new URLSearchParams(window.location.search);
    const debugSeconds = Number(params.get('cnt'));
    const waitSeconds = params.get('debug') === 'true' && Number.isInteger(debugSeconds) && debugSeconds > 0
        ? debugSeconds : 60;
    let timer;
    let autoCloseTimer;

    function closeModal() {
        bootstrap.Modal.getInstance(modal)?.hide();
    }

    modal.addEventListener('show.bs.modal', event => {
        const downloadUrl = event.relatedTarget?.getAttribute('data-bs-download');
        if (!downloadUrl) {
            event.preventDefault();
            return;
        }

        let remaining = waitSeconds;
        confirmButton.disabled = true;
        confirmButton.textContent = `我已支付 (${remaining})`;
        timer = setInterval(() => {
            remaining--;
            if (remaining > 0) {
                confirmButton.textContent = `我已支付 (${remaining})`;
                return;
            }

            clearInterval(timer);
            confirmButton.disabled = false;
            confirmButton.textContent = '我已支付';
            confirmButton.onclick = () => {
                const link = document.createElement('a');
                link.href = downloadUrl;
                link.target = '_blank';
                link.rel = 'noopener';
                link.download = '';
                document.body.appendChild(link);
                link.click();
                link.remove();
                closeModal();
            };
            autoCloseTimer = setTimeout(closeModal, 30000);
        }, 1000);
    });

    modal.addEventListener('hide.bs.modal', () => {
        clearInterval(timer);
        clearTimeout(autoCloseTimer);
        confirmButton.onclick = null;
        confirmButton.disabled = true;
    });

    document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(el => new bootstrap.Tooltip(el));
})();

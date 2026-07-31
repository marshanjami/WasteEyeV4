/**
 * static/js/history.js
 * Handles interactivity on the Classification History page:
 *   - Delete scan record (calls DELETE endpoint, removes row from DOM)
 *
 * Depends on: main.js
 */

'use strict';

document.addEventListener('DOMContentLoaded', () => {

  // ── Delete scan record ────────────────────────────────────────────────────────
  // Each delete button has data-scan-id set in the template.
  // On click: POST to /history/delete/<id>, then remove the row from the DOM.
  document.querySelectorAll('.delete-scan-btn').forEach(btn => {
    btn.addEventListener('click', async (e) => {
      e.stopPropagation();

      const scanId  = btn.dataset.scanId;
      const rowEl   = document.getElementById(`scan-row-${scanId}`);
      const cardEl  = document.getElementById(`scan-card-${scanId}`);

      // Confirm before deleting
      if (!confirm('Delete this scan record? This cannot be undone.')) return;

      btn.disabled = true;

      try {
        const response = await fetch(`/history/delete/${scanId}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' }
        });

        const data = await response.json();

        if (response.ok && data.success) {
          // Smoothly remove the table row (desktop) and card (mobile)
          [rowEl, cardEl].forEach(el => {
            if (!el) return;
            el.style.transition = 'opacity 0.3s, transform 0.3s';
            el.style.opacity    = '0';
            el.style.transform  = 'translateX(8px)';
            setTimeout(() => el.remove(), 300);
          });

          // Update item count
          updateItemCount(-1);

        } else {
          alert(data.error || 'Could not delete this record. Please try again.');
          btn.disabled = false;
        }

      } catch {
        alert('Network error. Please try again.');
        btn.disabled = false;
      }
    });
  });

  /**
   * Decrements the displayed item count by the given amount.
   * Updates the "Showing X items" label after a deletion.
   * @param {number} delta - typically -1
   */
  function updateItemCount(delta) {
    const countEl = document.getElementById('item-count');
    if (!countEl) return;

    const current = parseInt(countEl.dataset.count || '0', 10);
    const updated = Math.max(0, current + delta);
    countEl.dataset.count   = updated;
    countEl.textContent     =
      `Showing ${updated} item${updated !== 1 ? 's' : ''}`;
  }

});
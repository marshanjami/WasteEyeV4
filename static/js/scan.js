/**
 * static/js/scan.js
 * Handles all interactivity on the Scan page:
 *   - File selection and preview
 *   - Upload state / loading state / result state transitions
 *   - POSTing image to /predict
 *   - Rendering prediction result and recycling guide
 *   - Rendering similar recent scans (same class, with real images)
 *
 * Depends on: main.js (for capitalize utility)
 * Data dependency: window.RECENT_SCANS must be set before this script runs.
 *   This is done inline in scan.html:
 *     <script>window.RECENT_SCANS = {{ recent_scans | tojson | safe }};</script>
 */

'use strict';

document.addEventListener('DOMContentLoaded', () => {

  // ── Element references ──────────────────────────────────────────────────────
  const uploadState      = document.getElementById('upload-state');
  const loadingState     = document.getElementById('loading-state');
  const resultState      = document.getElementById('result-state');
  const dropZone         = document.getElementById('drop-zone');
  const fileInput        = document.getElementById('file-input');
  const previewContainer = document.getElementById('preview-container');
  const previewImg       = document.getElementById('preview-img');
  const previewFilename  = document.getElementById('preview-filename');
  const removeFileBtn    = document.getElementById('remove-file-btn');
  const classifyBtn      = document.getElementById('classify-btn');
  const classifyBtnText  = document.getElementById('classify-btn-text');
  const btnIconDefault   = document.getElementById('btn-icon-default');
  const btnIconSpinner   = document.getElementById('btn-icon-spinner');
  const errorMsg         = document.getElementById('error-msg');
  const errorText        = document.getElementById('error-text');

  // Result elements
  const resultTitle      = document.getElementById('result-title');
  const confidenceBadge  = document.getElementById('confidence-badge');
  const resultImage      = document.getElementById('result-image');
  const resultImageLabel = document.getElementById('result-image-label');
  const actionText       = document.getElementById('action-text');
  const stepsList        = document.getElementById('steps-list');
  const summaryText      = document.getElementById('summary-text');
  const scanAnotherBtn   = document.getElementById('scan-another-btn');
  const recentScansGrid  = document.getElementById('recent-scans-grid');
  const recentScansEmpty = document.getElementById('recent-scans-empty');
  const nearbyCentersPanel = document.getElementById('nearby-centers-panel');
  const nearbyCentersLink = document.getElementById('nearby-centers-link');
  const marketplacePanel = document.getElementById('marketplace-panel');
  const marketplaceLink = document.getElementById('marketplace-link');

  let selectedFile = null;

  // ── Open file picker ─────────────────────────────────────────────────────────
  dropZone.addEventListener('click', () => fileInput.click());
  dropZone.addEventListener('keydown', e => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      fileInput.click();
    }
  });

  // ── File selected ─────────────────────────────────────────────────────────────
  fileInput.addEventListener('change', () => {
    const file = fileInput.files[0];
    if (!file) return;
    selectedFile = file;

    previewImg.src              = URL.createObjectURL(file);
    previewFilename.textContent = file.name;
    previewContainer.classList.remove('hidden');

    classifyBtn.disabled = false;
    classifyBtn.classList.remove('opacity-50', 'cursor-not-allowed');
    errorMsg.classList.add('hidden');
  });

  // ── Remove selected file ──────────────────────────────────────────────────────
  removeFileBtn.addEventListener('click', resetUpload);

  // ── Classify button ───────────────────────────────────────────────────────────
  classifyBtn.addEventListener('click', async () => {
    if (!selectedFile) return;

    showLoadingState();

    const formData = new FormData();
    formData.append('image', selectedFile);

    try {
      const response = await fetch('/predict', {
        method: 'POST',
        body:   formData
      });

      const data = await response.json();

      if (!response.ok || data.error) {
        hideLoadingState();
        showError(data.error || 'Something went wrong. Please try again.');
        return;
      }

      renderResult(data);

    } catch {
      hideLoadingState();
      showError('Could not reach the server. Make sure Flask is running.');
    }
  });

  // ── Scan another image ────────────────────────────────────────────────────────
  scanAnotherBtn.addEventListener('click', () => {
    resetUpload();
    resultState.classList.add('hidden');
    uploadState.classList.remove('hidden');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  // ── State transitions ─────────────────────────────────────────────────────────
  function showLoadingState() {
    uploadState.classList.add('hidden');
    loadingState.classList.remove('hidden');
    resultState.classList.add('hidden');
    classifyBtn.disabled        = true;
    classifyBtnText.textContent = 'Classifying...';
    btnIconDefault.classList.add('hidden');
    btnIconSpinner.classList.remove('hidden');
  }

  function hideLoadingState() {
    loadingState.classList.add('hidden');
    uploadState.classList.remove('hidden');
    classifyBtn.disabled        = false;
    classifyBtnText.textContent = 'Classify Waste';
    btnIconDefault.classList.remove('hidden');
    btnIconSpinner.classList.add('hidden');
  }

  // ── Render prediction result ──────────────────────────────────────────────────
  function renderResult(data) {
    const rec  = data.recommendation;
    const cls  = data.predicted_class;
    const conf = Number(data.confidence).toFixed(1);

    // Header — impact points removed
    resultTitle.textContent     = `Prediction Result: ${capitalize(cls)}`;
    confidenceBadge.innerHTML   =
      `<span class="w-1.5 h-1.5 rounded-full bg-primary" aria-hidden="true"></span>
       ${conf}% match confidence`;
    resultImageLabel.textContent = capitalize(cls);

    // Real image from server
    if (data.image_url) {
      resultImage.src = data.image_url;
      resultImage.alt = `Scanned ${cls} waste item`;
    }

    // Recommended action
    actionText.textContent = rec.action;

    // Disposal steps
    stepsList.innerHTML = '';
    rec.steps.forEach((step, i) => {
      const li = document.createElement('li');
      li.className = 'flex items-start gap-3';
      li.innerHTML =
        `<span class="w-6 h-6 rounded-full bg-primary text-gray-900 text-xs font-bold
                      font-body flex items-center justify-center flex-shrink-0 mt-0.5"
               aria-hidden="true">${i + 1}</span>
         <span class="text-sm text-gray-700 font-body leading-relaxed">${step}</span>`;
      stepsList.appendChild(li);
    });

    summaryText.textContent = rec.summary;

    if (data.recycling_centers_url) {
      nearbyCentersLink.href = data.recycling_centers_url;
      nearbyCentersPanel.classList.remove('hidden');
    }

    if (marketplacePanel && marketplaceLink) {
      marketplaceLink.href = `/marketplace/new?category=${encodeURIComponent(cls)}`;
      marketplacePanel.classList.remove('hidden');
    }

    // Similar scans — use server-returned similar_scans (same class)
    renderSimilarScans(data.similar_scans || []);

    // Switch to result state
    loadingState.classList.add('hidden');
    uploadState.classList.add('hidden');
    resultState.classList.remove('hidden');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  // ── Render similar recent scans ───────────────────────────────────────────────
  function renderSimilarScans(scans) {
    recentScansGrid.innerHTML = '';

    if (!scans || scans.length === 0) {
      recentScansEmpty.classList.remove('hidden');
      recentScansGrid.classList.add('hidden');
      return;
    }

    recentScansEmpty.classList.add('hidden');
    recentScansGrid.classList.remove('hidden');

    scans.forEach(item => {
      const isRecyclable = item.recyclable;
      const card         = document.createElement('div');
      card.className     = 'bg-white rounded-2xl shadow-card p-3 flex items-center gap-3';

      const imgHtml = item.image_url
        ? `<img src="${item.image_url}"
                alt="${item.predicted_class} waste item"
                class="w-14 h-14 rounded-xl object-cover flex-shrink-0 border border-gray-100" />`
        : `<div class="w-14 h-14 rounded-xl flex-shrink-0 flex items-center justify-center
                       ${isRecyclable ? 'bg-green-50' : 'bg-orange-50'}"
                aria-hidden="true">
             <svg class="w-6 h-6 ${isRecyclable ? 'text-secondary' : 'text-orange-400'}"
                  fill="none" stroke="currentColor" viewBox="0 0 24 24">
               <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                     d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586
                        a2 2 0 012.828 0L20 14"/>
             </svg>
           </div>`;

      const tagClass = isRecyclable ? 'tag-recyclable' : 'tag-nonrecyclable';
      const tagIcon  = isRecyclable ? '♻' : '✕';

      card.innerHTML =
        `${imgHtml}
         <div class="flex-1 min-w-0">
           <p class="text-xs text-neutral font-body mb-0.5">${item.timestamp}</p>
           <p class="text-sm font-semibold text-gray-900 font-body capitalize mb-1.5">
             ${item.predicted_class}
           </p>
           <span class="${tagClass}">${tagIcon} ${item.history_tag.label}</span>
         </div>`;

      recentScansGrid.appendChild(card);
    });
  }

  // ── Helpers ───────────────────────────────────────────────────────────────────
  function resetUpload() {
    selectedFile                = null;
    fileInput.value             = '';
    previewContainer.classList.add('hidden');
    classifyBtn.disabled        = true;
    classifyBtn.classList.add('opacity-50', 'cursor-not-allowed');
    classifyBtnText.textContent = 'Classify Waste';
    btnIconDefault.classList.remove('hidden');
    btnIconSpinner.classList.add('hidden');
    errorMsg.classList.add('hidden');
  }

  function showError(message) {
    errorText.textContent = '⚠ ' + message;
    errorMsg.classList.remove('hidden');
  }

});

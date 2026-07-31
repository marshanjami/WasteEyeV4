'use strict';
document.addEventListener('DOMContentLoaded', () => {
  const category = window.RECYCLING_CATEGORY || '';
  const list = document.getElementById('centers-list');
  const empty = document.getElementById('centers-empty');
  const status = document.getElementById('location-status');
  const useLocation = document.getElementById('use-location-btn');
  async function loadCenters(position) {
    const params = new URLSearchParams();
    if (category) params.set('category', category);
    if (position) { params.set('latitude', position.coords.latitude); params.set('longitude', position.coords.longitude); }
    try { const response = await fetch(`/api/recycling-centers?${params.toString()}`); const data = await response.json(); if (!response.ok) throw new Error(data.error || 'Could not load recycling centres.'); renderCenters(data.centers, data.location_used); } catch (error) { status.textContent = error.message; }
  }
  function renderCenters(centers, locationUsed) {
    list.innerHTML = ''; empty.classList.toggle('hidden', centers.length !== 0); if (!centers.length) return;
    status.textContent = locationUsed ? 'Centres are ordered from nearest to farthest.' : 'Share your location to order these centres by distance.';
    centers.forEach(center => {
      const categories = center.accepted_categories.map(item => `<span class="inline-flex bg-primary/15 text-secondary text-xs font-semibold px-2 py-1 rounded-full">${escapeHtml(item)}</span>`).join(' ');
      const distance = center.distance_km === null ? 'Distance available after location is shared' : `${center.distance_km} km away`;
      const directions = `https://www.google.com/maps/dir/?api=1&destination=${center.latitude},${center.longitude}`;
      const contact = center.contact_info ? `<p class="text-sm text-neutral font-body mt-3">${escapeHtml(center.contact_info)}</p>` : '';
      const item = document.createElement('li'); item.innerHTML = `<article class="card h-full flex flex-col"><p class="text-xs font-semibold text-secondary font-body uppercase tracking-wider">${distance}</p><h2 class="font-body font-bold text-gray-900 text-lg mt-2">${escapeHtml(center.name)}</h2>${contact}<div class="flex flex-wrap gap-2 mt-4">${categories}</div><a class="btn-secondary justify-center mt-5" target="_blank" rel="noopener" href="${directions}">Open directions</a></article>`; list.appendChild(item);
    });
  }
  function escapeHtml(value) { const node = document.createElement('span'); node.textContent = value || ''; return node.innerHTML; }
  useLocation.addEventListener('click', () => { if (!navigator.geolocation) { status.textContent = 'Location is not supported by this browser.'; return; } status.textContent = 'Requesting your location…'; navigator.geolocation.getCurrentPosition(position => loadCenters(position), () => { status.textContent = 'Location was not shared. Showing available centres instead.'; loadCenters(); }, { enableHighAccuracy: true, timeout: 10000, maximumAge: 300000 }); });
  loadCenters();
});

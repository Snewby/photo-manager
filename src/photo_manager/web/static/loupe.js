/* The 100% zoom: the camera's own JPEG at full size over the preview.
 *
 * Shared by the card's review and the Library's photo view. Open it by
 * clicking the picture (it zooms to where you clicked) or with Z; move the
 * pointer to look around, click or press Z / Esc to go back to the whole
 * frame.
 *
 * **The point you zoomed to is kept as you move between frames.** That is the
 * whole use of it in a burst: zoom to the eyes on the first frame, then
 * arrow through the rest and see which is sharpest at the same spot.
 *
 * The full-size file is ~15 MB off a 25 MB/s card reader, so the preview
 * stays on screen underneath while it arrives and the label says so.
 */

'use strict';

window.Loupe = (() => {
  function create(stage, preview) {
    const layer = document.createElement('div');
    layer.className = 'loupe';
    layer.hidden = true;
    const image = document.createElement('img');
    image.className = 'loupe__image';
    image.alt = '';
    image.draggable = false;
    const label = document.createElement('span');
    label.className = 'loupe__label';
    layer.append(image, label);
    stage.append(layer);

    const state = { open: false, url: null, fx: 0.5, fy: 0.5 };

    function place() {
      const width = image.naturalWidth;
      const height = image.naturalHeight;
      if (!width) return;
      const box = layer.getBoundingClientRect();
      const x = width > box.width ? -state.fx * (width - box.width) : (box.width - width) / 2;
      const y = height > box.height ? -state.fy * (height - box.height) : (box.height - height) / 2;
      image.style.transform = `translate(${Math.round(x)}px, ${Math.round(y)}px)`;
    }

    function load(url) {
      if (state.url === url) { place(); return; }
      state.url = url;
      layer.classList.add('loupe--loading');
      label.textContent = 'Loading full size…';
      image.removeAttribute('src');
      if (!url) {
        label.textContent = 'No full-size JPEG for this frame';
        return;
      }
      image.onload = () => {
        if (state.url !== url) return;
        layer.classList.remove('loupe--loading');
        label.textContent = '100% · click or Z to fit';
        place();
      };
      image.onerror = () => {
        if (state.url !== url) return;
        label.textContent = 'The full-size file could not be read';
      };
      image.src = url;
    }

    function open(url, fx = state.fx, fy = state.fy) {
      state.fx = clamp(fx);
      state.fy = clamp(fy);
      state.open = true;
      layer.hidden = false;
      stage.classList.add('is-zoomed');
      load(url);
    }

    function close() {
      state.open = false;
      layer.hidden = true;
      stage.classList.remove('is-zoomed');
    }

    /* Click the picture: zoom to that point. */
    preview.addEventListener('click', (event) => {
      if (state.open || !api.urlFor) return;
      const box = preview.getBoundingClientRect();
      open(api.urlFor(), (event.clientX - box.left) / box.width,
        (event.clientY - box.top) / box.height);
    });

    /* Look around by moving the pointer; click to go back to the whole frame. */
    layer.addEventListener('pointermove', (event) => {
      const box = layer.getBoundingClientRect();
      state.fx = clamp((event.clientX - box.left) / box.width);
      state.fy = clamp((event.clientY - box.top) / box.height);
      place();
    });
    layer.addEventListener('click', close);
    window.addEventListener('resize', () => { if (state.open) place(); });

    const api = {
      urlFor: null,
      get isOpen() { return state.open; },
      toggle() {
        if (state.open) close();
        else if (api.urlFor) open(api.urlFor());
      },
      close,
      /** The frame changed: if zoomed, show the new one at the same point. */
      follow(url) { if (state.open) load(url); },
    };
    return api;
  }

  function clamp(value) { return Math.min(1, Math.max(0, value)); }

  return { create };
})();

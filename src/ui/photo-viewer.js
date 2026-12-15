import { panoramaTileSource } from './panorama-config.js';

// Same-origin, pinned library. No CDN requirement, generated spheres, giant
// client-side image processing or second WebGL context on a weak computer.
let libraryReady;
function loadViewer() {
    libraryReady ??= new Promise((resolve, reject) => {
        const script = document.createElement('script');
        const timer = setTimeout(() => fail(new Error('Panorama viewer timed out')), 15000);
        function fail(error) { clearTimeout(timer); script.remove(); libraryReady = undefined; reject(error); }
        script.src = new URL('../../assets/vendor/openseadragon/openseadragon.min.js', import.meta.url).href;
        script.onload = () => { clearTimeout(timer); resolve(window.OpenSeadragon); };
        script.onerror = () => fail(new Error('Panorama viewer could not be loaded'));
        document.head.appendChild(script);
    });
    return libraryReady;
}

export function createPhotoViewer() {
    const overlay = document.createElement('div');
    overlay.className = 'photo-viewer';
    overlay.hidden = true;
    overlay.setAttribute('role', 'dialog');
    overlay.setAttribute('aria-modal', 'true');
    overlay.setAttribute('aria-label', 'Mission photograph');
    overlay.innerHTML = `
        <div class="photo-viewer__card">
            <div class="photo-viewer__stage"></div>
            <div class="photo-viewer__bar">
                <div class="photo-viewer__text">
                    <p class="photo-viewer__title"></p>
                    <p class="photo-viewer__credit"></p>
                    <details class="photo-viewer__source"><summary>Image information</summary><p></p></details>
                </div>
                <div class="photo-viewer__tools" aria-label="Panorama controls" hidden>
                    <button type="button" data-action="out" aria-label="Zoom out panorama">−</button>
                    <button type="button" data-action="in" aria-label="Zoom in panorama">+</button>
                    <button type="button" data-action="reset">Reset view</button>
                </div>
                <button class="photo-viewer__close" aria-label="Close photo">×</button>
            </div>
            <p class="photo-viewer__hint" role="status"></p>
        </div>`;
    document.body.appendChild(overlay);
    const stage = overlay.querySelector('.photo-viewer__stage');
    const hint = overlay.querySelector('.photo-viewer__hint');
    const tools = overlay.querySelector('.photo-viewer__tools');
    let viewer, opened = 0, returnFocus;
    const signal = visible => document.dispatchEvent(new CustomEvent('stargazing:photo-viewer', { detail: { visible } }));

    function close() {
        ++opened;
        viewer?.destroy(); viewer = undefined;
        stage.replaceChildren(); overlay.hidden = true;
        signal(false);
        if (returnFocus?.isConnected) returnFocus.focus();
    }

    async function open(photo) {
        const current = ++opened;
        if (overlay.hidden) returnFocus = document.activeElement;
        viewer?.destroy(); viewer = undefined;
        overlay.hidden = false;
        overlay.dataset.type = photo.type;
        overlay.setAttribute('aria-label', photo.title);
        overlay.querySelector('.photo-viewer__title').textContent = photo.title;
        const credit = overlay.querySelector('.photo-viewer__credit');
        credit.replaceChildren(document.createTextNode(`Image: ${photo.credit} · `));
        const source = document.createElement('a');
        source.href = photo.source; source.textContent = 'NASA source'; source.target = '_blank'; source.rel = 'noopener noreferrer';
        credit.appendChild(source);
        const details = overlay.querySelector('.photo-viewer__source');
        details.hidden = photo.type !== 'pano'; details.open = false;
        details.querySelector('p').textContent = `${photo.capture ?? ''}. ${photo.processing ?? ''} ` +
            `Native source: ${photo.width} × ${photo.height} pixels. Historical scene; not matched to the selected route Sol. ` +
            '360° horizontally in the published mosaic projection. Missing source regions remain missing; no measured full-sky coverage is implied.';
        tools.hidden = true;
        stage.replaceChildren();
        overlay.querySelector('.photo-viewer__close').focus();
        signal(true);
        if (photo.type !== 'pano') {
            const image = new Image(); image.src = photo.src; image.alt = photo.title;
            stage.appendChild(image);
            return;
        }
        hint.textContent = 'Loading the NASA panorama…';
        try {
            const tileSource = panoramaTileSource(photo, document.baseURI);
            const OSD = await loadViewer();
            if (current !== opened) return;
            const container = document.createElement('div');
            container.className = 'photo-viewer__pano';
            container.setAttribute('aria-label', '360-degree NASA mosaic. Drag to pan; use arrow keys or scroll to zoom.');
            stage.appendChild(container);
            viewer = OSD({
                element: container, tileSources: tileSource,
                drawer: 'canvas', showNavigationControl: false, showNavigator: false,
                wrapHorizontal: true, wrapVertical: false,
                maxImageCacheCount: 80, imageLoaderLimit: 6,
                // Preserve native detail; lower levels only cover smaller views.
                maxZoomPixelRatio: 1, minZoomImageRatio: 1,
                constrainDuringPan: true, visibilityRatio: 1,
                animationTime: .2, blendTime: .15,
                gestureSettingsMouse: { clickToZoom: false, dblClickToZoom: true, scrollToZoom: true },
                gestureSettingsTouch: { pinchToZoom: true, clickToZoom: false, flickEnabled: false },
            });
            const active = viewer;
            function initialView() {
                const zoom = Math.max(photo.initialZoom ?? 4, container.clientHeight / container.clientWidth * photo.width / photo.height);
                active.viewport.zoomTo(zoom, null, true);
                active.viewport.panTo(new OSD.Point(.5, (photo.initialCenterY ?? .3) * photo.height / photo.width), true);
                active.viewport.applyConstraints(true);
            }
            active.addHandler('open', () => {
                if (current !== opened) return;
                initialView(); tools.hidden = false;
                hint.textContent = 'Drag around 360° · Scroll or use + / − to zoom · Original NASA mosaic; no added sky or ground';
            });
            active.addHandler('tile-load-failed', () => {
                if (current !== opened) return;
                hint.textContent = 'Some image tiles could not be loaded. Close and reopen to retry, or open the NASA source.';
            });
            active.addHandler('open-failed', () => {
                if (current !== opened) return;
                hint.textContent = 'Panorama unavailable. Open the NASA source to view the original image.';
            });
            tools.onclick = event => {
                if (current !== opened) return;
                const action = event.target.closest('button')?.dataset.action;
                if (action === 'reset') initialView();
                else if (action) { active.viewport.zoomBy(action === 'in' ? 1.5 : 1/1.5); active.viewport.applyConstraints(); }
            };
        } catch (error) {
            if (current !== opened) return;
            const image = new Image(); image.src = photo.src; image.alt = `${photo.title} — preview only`;
            image.className = 'photo-viewer__fallback'; stage.replaceChildren(image);
            hint.textContent = `${error.message}. Showing a preview only; open the NASA source for the original.`;
        }
    }
    overlay.querySelector('.photo-viewer__close').addEventListener('click', close);
    overlay.addEventListener('click', event => { if (event.target === overlay) close(); });
    overlay.addEventListener('keydown', event => event.stopPropagation());
    window.addEventListener('keydown', event => {
        if (overlay.hidden) return;
        // Keep map keyboard controls from changing the hidden globe.
        if (event.key === 'Escape') { event.stopPropagation(); close(); }
        else if (event.key === 'Tab') {
            const focusable = [...overlay.querySelectorAll('button, a[href], summary, [tabindex="0"]')]
                .filter(element => element.getClientRects().length && !element.disabled);
            const target = event.shiftKey && document.activeElement === focusable[0] ? focusable.at(-1) :
                !event.shiftKey && document.activeElement === focusable.at(-1) ? focusable[0] : undefined;
            if (target) { event.preventDefault(); target.focus(); }
        }
    }, true);
    return { open, close };
}

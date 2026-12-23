'use strict';

/* Fingers, pen and mouse on one surface: a single pointer moves, two zoom around their middle.
   `move(dx, dy)` and `zoom(factor, x, y)` get distances in the surface's own pixels. `tap(x, y, twice)` is a press that went nowhere,
   `swipe(direction)` a quick sideways stroke, which only counts while `resting()` says nothing is zoomed. */
function gestures(host, { move, zoom, tap, swipe, resting = () => false, accepts = () => true, change = () => {} }) {
  const held = new Map();
  let first = null, lastTap = null;
  const place = event => { const box = host.getBoundingClientRect(); return { x: event.clientX - box.left, y: event.clientY - box.top }; };
  const middle = () => {
    const [a, b = a] = held.values();
    return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, apart: Math.hypot(a.x - b.x, a.y - b.y) };
  };
  host.addEventListener('pointerdown', event => {
    if (event.pointerType === 'mouse' && event.button !== 0 || held.size > 1 || !accepts(event)) return;
    held.set(event.pointerId, place(event));
    try { host.setPointerCapture(event.pointerId); } catch { /* The pointer has already left. */ }
    first = held.size === 1 ? { ...place(event), at: event.timeStamp, moved: false } : first && { ...first, moved: true, many: true };
    if (held.size === 1) change(true);
  });
  host.addEventListener('pointermove', event => {
    if (!held.has(event.pointerId)) return;
    const before = middle();
    held.set(event.pointerId, place(event));
    const after = middle();
    if (Math.hypot(after.x - first.x, after.y - first.y) > 8) first.moved = true;
    if (!first.moved) return;
    move(after.x - before.x, after.y - before.y);
    if (held.size > 1 && before.apart > 0 && after.apart > 0) zoom(after.apart / before.apart, after.x, after.y);
  });
  const leave = event => {
    if (!held.delete(event.pointerId) || held.size) return;
    change(false);
    if (event.type !== 'pointerup') return;
    const { x, y } = place(event), across = x - first.x, down = y - first.y, took = event.timeStamp - first.at;
    if (!first.moved) {
      const twice = !!lastTap && event.timeStamp - lastTap.at < 320 && Math.hypot(x - lastTap.x, y - lastTap.y) < 30;
      lastTap = twice ? null : { x, y, at: event.timeStamp };
      tap?.(x, y, twice);
    } else if (!first.many && resting() && took < 600 && Math.abs(across) > 45 && Math.abs(across) > Math.abs(down) * 1.6) swipe?.(across < 0 ? 1 : -1);
  };
  host.addEventListener('pointerup', leave);
  host.addEventListener('pointercancel', leave);
}

/* A picture that fits its surface, zooms with two fingers, a double tap or the wheel, and never leaves it. */
function zoomable(host, picture, { swipe, tap, closer } = {}) {
  const view = { x: 0, y: 0, scale: 1 };
  const draw = () => {
    const spare = side => Math.max(0, (picture[`offset${side}`] * view.scale - host[`client${side}`]) / 2);
    view.x = Math.min(spare('Width'), Math.max(-spare('Width'), view.x));
    view.y = Math.min(spare('Height'), Math.max(-spare('Height'), view.y));
    picture.style.setProperty('transform', `translate(${view.x}px,${view.y}px) scale(${view.scale})`);
    host.toggleAttribute('data-zoomed', view.scale > 1);
  };
  const zoom = (factor, x, y) => {
    const scale = Math.min(8, Math.max(1, view.scale * factor)), by = scale / view.scale;
    const fromX = x - host.clientWidth / 2, fromY = y - host.clientHeight / 2;
    view.x = fromX - (fromX - view.x) * by;
    view.y = fromY - (fromY - view.y) * by;
    view.scale = scale;
    draw();
    if (scale > 1) closer?.();
  };
  gestures(host, { zoom, swipe, resting: () => view.scale === 1,
    move: (dx, dy) => { if (view.scale > 1) { view.x += dx; view.y += dy; draw(); } },
    tap: (x, y, twice) => twice ? zoom(view.scale > 1 ? 1 / view.scale : 2.5, x, y) : tap?.() });
  host.addEventListener('wheel', event => {
    event.preventDefault();
    const box = host.getBoundingClientRect();
    zoom(event.deltaY > 0 ? .87 : 1.15, event.clientX - box.left, event.clientY - box.top);
  }, { passive: false });
  return { view, reset: () => { Object.assign(view, { x: 0, y: 0, scale: 1 }); draw(); } };
}

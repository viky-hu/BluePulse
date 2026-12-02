/**
 * Adapted from React Bits TechText by David Haz (2026).
 * Upstream 249231e58bac4a16e209634509ace340beab6e6e, ts-default/TextAnimations/TechText.
 * MIT + Commons Clause: see docs/licenses/react-bits-TechText-LICENSE.md.
 * The original scan, spring, kick, frame, label and speck algorithms are retained.
 * SVG owns glyph rendering/layout; Canvas draws only the original frame details.
 */
export type TechGlyphLayout = {
    char: string;
    index: number;
    x: number;
    baseline: number;
    box: {
        x1: number;
        y1: number;
        x2: number;
        y2: number;
    };
};
export type TechGlyph = TechGlyphLayout & {
    offset: {
        x: number;
        y: number;
    };
    velocity: {
        x: number;
        y: number;
    };
    outline: number;
};
export type TechLayout = {
    width: number;
    height: number;
    size: number;
    left: number;
    right: number;
    top: number;
    bottom: number;
    glyphs: TechGlyphLayout[];
};
type Settings = {
    specks: number;
    speed: number;
    labels: boolean;
    selection: boolean;
    bounce: number;
};
type Kick = {
    index: number;
    at: number;
    velocity: number;
};
const LABEL_FONT = '10px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
const SPRING = 320;
const KICK_DECAY = 0.62;
// Slow only the idle scan; pointer response, springs and perimeter specks stay native.
const IDLE_SWEEP_SPEED = 0.1;
const approach = (current: number, target: number, dt: number, seconds: number) => current + (target - current) * (1 - Math.exp(-dt / seconds));
const clamp01 = (value: number) => Math.min(1, Math.max(0, Number(value) || 0));
const noise = (...values: number[]) => {
    let h = 2166136261;
    for (const value of values) {
        h = Math.imul(h ^ (value | 0), 16777619);
        h ^= h >>> 13;
        h = Math.imul(h, 0x5bd1e995);
        h ^= h >>> 15;
    }
    return (h >>> 0) / 4294967296;
};
const signed = (value: number) => (value > 0 ? `+${value}` : value < 0 ? `−${-value}` : '0');
export function createTechTextEngine(options: {
    canvas: HTMLCanvasElement;
    hit: SVGRectElement;
    layer: SVGGElement;
    layout: TechLayout;
    locate: (event: Pick<PointerEvent, 'clientX' | 'clientY'>) => {
        x: number;
        y: number;
    };
    render: (glyphs: TechGlyph[]) => void;
}) {
    const { canvas, hit: container, layer, render } = options;
    const ctx = canvas.getContext('2d');
    if (!ctx)
        return null;
    let layout = options.layout;
    let glyphs: TechGlyph[] = [];
    let dpr = 1, raf = 0, last = 0, clock = 0, pulse = 0, dragging = -1, captured: number | null = null;
    let running = false, accepting = false, disposed = false, placed = false, frameNumber = 0;
    const media = window.matchMedia('(prefers-reduced-motion: reduce)');
    const settings: Settings = { specks: 15, speed: 1, labels: true, selection: true, bounce: .4 };
    const pointer = { x: 0, y: 0, inside: false }, grab = { x: 0, y: 0 }, lens = { x: 0, y: 0 };
    const press = { x: 0, y: 0, time: 0, index: -1 };
    const frame = { x1: 0, y1: 0, x2: 0, y2: 0, alpha: 0, index: -1 };
    const kicks: Kick[] = [];
    let clientPoint: Pick<PointerEvent, 'clientX' | 'clientY'> | null = null;
    const release = () => { if (captured !== null && container.hasPointerCapture(captured))
        container.releasePointerCapture(captured); captured = null; };
    const resize = (next: TechLayout) => {
        const ratio = next.size / layout.size;
        layout = next;
        glyphs = next.glyphs.map((glyph, i) => {
            const old = glyphs[i];
            return { ...glyph, offset: { x: (old?.offset.x ?? 0) * ratio, y: (old?.offset.y ?? 0) * ratio }, velocity: { x: (old?.velocity.x ?? 0) * ratio, y: (old?.velocity.y ?? 0) * ratio }, outline: old?.outline ?? 0 };
        });
        // A held pointer must use the new scene coordinates too; otherwise the next
        // frame immediately overwrites the scaled offset with the old drag anchor.
        if (dragging >= 0 && clientPoint) {
            const point = options.locate(clientPoint);
            pointer.x = point.x;
            pointer.y = point.y;
            grab.x = point.x - glyphs[dragging].offset.x;
            grab.y = point.y - glyphs[dragging].offset.y;
        }
        dpr = Math.min(window.devicePixelRatio || 1, 2);
        canvas.width = Math.max(1, Math.round(next.width * dpr));
        canvas.height = Math.max(1, Math.round(next.height * dpr));
        placed = false;
        frame.index = -1;
        frame.alpha = 0;
        render(glyphs);
        wake();
    };
    const glyphAt = (x: number, y: number) => {
        if (!layout || y < layout.top - 24 || y > layout.bottom + 24)
            return -1;
        let best = -1;
        let bestDistance = Infinity;
        glyphs.forEach((glyph, i) => {
            const x1 = glyph.box.x1 + glyph.offset.x;
            const x2 = glyph.box.x2 + glyph.offset.x;
            const d = x < x1 ? x1 - x : x > x2 ? x - x2 : 0;
            if (d < bestDistance) {
                bestDistance = d;
                best = i;
            }
        });
        return bestDistance < 28 ? best : -1;
    };
    const crisp = (value: number) => (Math.round(value * dpr) + 0.5) / dpr;
    const perimeterPoint = (distance: number, w: number, h: number): [
        number,
        number,
        number,
        number
    ] => {
        let d = ((distance % (2 * (w + h))) + 2 * (w + h)) % (2 * (w + h));
        if (d < w)
            return [frame.x1 + d, frame.y1, 0, -1];
        d -= w;
        if (d < h)
            return [frame.x2, frame.y1 + d, 1, 0];
        d -= h;
        if (d < w)
            return [frame.x2 - d, frame.y2, 0, 1];
        d -= w;
        return [frame.x1, frame.y2 - d, -1, 0];
    };
    const drawSpecks = (s: Settings, a: number, accent: string) => {
        const w = frame.x2 - frame.x1;
        const h = frame.y2 - frame.y1;
        if (w < 2 || h < 2)
            return;
        const perimeter = 2 * (w + h);
        const seed = frame.index + 1;
        const grid = 3;
        ctx.fillStyle = accent;
        ctx.strokeStyle = accent;
        for (let k = 0; k < s.specks; k++) {
            const period = 0.5 + noise(seed, k, 11) * 1.2;
            const t = pulse / period + noise(seed, k, 17);
            const cycle = Math.floor(t);
            const life = t - cycle;
            if (life > 0.7)
                continue;
            const [px, py, nx, ny] = perimeterPoint(noise(seed, k, cycle) * perimeter, w, h);
            const pick = noise(seed, k, cycle, 2);
            const size = pick < 0.46 ? 2 : pick < 0.7 ? 3 : pick < 0.84 ? 5 : pick < 0.94 ? 8 : 11;
            const large = size >= 8;
            const out = (large ? 9 : 4) + Math.floor(noise(seed, k, cycle, 1) * 5) * grid;
            const x = frame.x1 + Math.round((px + nx * out - frame.x1) / grid) * grid;
            const y = frame.y1 + Math.round((py + ny * out - frame.y1) / grid) * grid;
            const tone = noise(seed, k, cycle, 3);
            const blink = life < 0.06 || (life > 0.32 && life < 0.36) ? 0.35 : 1;
            const alpha = a * (large ? 0.3 + 0.4 * tone : 0.3 + 0.6 * tone) * blink;
            const left = Math.round(x - size / 2);
            const top = Math.round(y - size / 2);
            ctx.globalAlpha = alpha;
            if (tone < 0.26 || (large && tone < 0.78)) {
                ctx.strokeRect(left + 0.5, top + 0.5, size, size);
                if (large && tone > 0.5)
                    ctx.fillRect(Math.round(x) - 1, Math.round(y) - 1, 2, 2);
            }
            else {
                ctx.fillRect(left, top, size, size);
            }
        }
        for (let j = 0; j < 2; j++) {
            const head = (pulse * 0.42 * s.speed + j * 0.5) * perimeter;
            for (let i = 0; i < 4; i++) {
                const [x, y] = perimeterPoint(head - i * 6, w, h);
                const size = i === 0 ? 3 : 2;
                ctx.globalAlpha = a * [0.95, 0.55, 0.32, 0.16][i];
                ctx.fillRect(Math.round(x - size / 2), Math.round(y - size / 2), size, size);
            }
        }
        ctx.globalAlpha = 1;
    };
    const drawFrame = (s: Settings, accent: string) => {
        const glyph = glyphs[frame.index];
        if (!glyph || frame.alpha < 0.01)
            return;
        const a = frame.alpha;
        const x1 = crisp(frame.x1);
        const y1 = crisp(frame.y1);
        const x2 = crisp(frame.x2);
        const y2 = crisp(frame.y2);
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.fillStyle = accent;
        ctx.strokeStyle = accent;
        ctx.lineWidth = 1;
        const moved = Math.hypot(glyph.offset.x, glyph.offset.y);
        if (moved > 1) {
            const hx = (glyph.box.x1 + glyph.box.x2) / 2;
            const hy = (glyph.box.y1 + glyph.box.y2) / 2;
            ctx.beginPath();
            ctx.moveTo(hx, hy);
            ctx.lineTo(hx + glyph.offset.x, hy + glyph.offset.y);
            ctx.setLineDash([3, 4]);
            ctx.globalAlpha = 0.45 * a;
            ctx.stroke();
            ctx.setLineDash([]);
            ctx.beginPath();
            ctx.rect(Math.round(hx) - 2, Math.round(hy) - 2, 4, 4);
            ctx.globalAlpha = 0.7 * a;
            ctx.fill();
        }
        ctx.beginPath();
        ctx.rect(x1, y1, x2 - x1, y2 - y1);
        ctx.globalAlpha = 0.5 * a;
        ctx.stroke();
        ctx.beginPath();
        for (const [cx, cy] of [
            [x1, y1],
            [x2, y1],
            [x2, y2],
            [x1, y2]
        ]) {
            ctx.rect(Math.round(cx) - 2, Math.round(cy) - 2, 5, 5);
        }
        ctx.globalAlpha = 0.95 * a;
        ctx.fill();
        ctx.globalAlpha = 1;
        if (s.specks > 0)
            drawSpecks(s, a, accent);
        if (!s.labels)
            return;
        ctx.font = LABEL_FONT;
        ctx.textAlign = 'left';
        ctx.textBaseline = 'bottom';
        ctx.fillStyle = accent;
        ctx.globalAlpha = 0.62 * a;
        const label = moved > 1
            ? `${signed(Math.round(glyph.offset.x))}, ${signed(Math.round(-glyph.offset.y))}`
            : `${glyph.char}  ${Math.round(glyph.box.x2 - glyph.box.x1)} × ${Math.round(glyph.box.y2 - glyph.box.y1)}`;
        ctx.fillText(label, Math.round(frame.x1), Math.round(frame.y1) - 7);
        ctx.globalAlpha = 1;
    };
    const kick = (index: number) => {
        const strength = (layout.size) * 11;
        kicks.push({ index, at: pulse, velocity: strength });
        for (let d = 1; d < glyphs.length; d++) {
            const velocity = strength * Math.pow(KICK_DECAY, d);
            if (velocity < 30)
                break;
            for (const j of [index - d, index + d]) {
                if (j >= 0 && j < glyphs.length)
                    kicks.push({ index: j, at: pulse + d * 0.055, velocity });
            }
        }
        wake();
    };
    const tick = (now: number) => {
        raf = 0;
        if (!running || disposed || document.hidden || media.matches)
            return;
        const dt = Math.min(.05, Math.max(.001, (now - last) / 1000));
        last = now;
        const s = settings;
        const sweeping = !pointer.inside && dragging < 0;
        if (sweeping)
            clock += dt * s.speed * IDLE_SWEEP_SPEED;
        pulse += dt;
        let targetX = pointer.x, targetY = pointer.y;
        if (sweeping) {
            targetX = layout.left + (layout.right - layout.left) * (.5 - .5 * Math.cos(clock * .45));
            targetY = layout.top + (layout.bottom - layout.top) * (.45 + .1 * Math.sin(clock * .8));
        }
        if (!placed) {
            lens.x = targetX;
            lens.y = targetY;
            placed = true;
        }
        const lag = pointer.inside ? .05 : .22;
        lens.x = approach(lens.x, targetX, dt, lag);
        lens.y = approach(lens.y, targetY, dt, lag);
        for (let k = kicks.length - 1; k >= 0; k--) {
            if (kicks[k].at > pulse)
                continue;
            if (glyphs[kicks[k].index])
                glyphs[kicks[k].index].velocity.y -= kicks[k].velocity;
            kicks.splice(k, 1);
        }
        const damping = 2 * Math.sqrt(SPRING) * (1 - clamp01(s.bounce) * .96);
        glyphs.forEach((glyph, i) => {
            if (i === dragging) {
                glyph.offset.x = approach(glyph.offset.x, pointer.x - grab.x, dt, .03);
                glyph.offset.y = approach(glyph.offset.y, pointer.y - grab.y, dt, .03);
                glyph.velocity.x = 0;
                glyph.velocity.y = 0;
                return;
            }
            const { offset, velocity } = glyph;
            if (Math.abs(offset.x) < .05 && Math.abs(offset.y) < .05 && Math.hypot(velocity.x, velocity.y) < .5) {
                offset.x = offset.y = velocity.x = velocity.y = 0;
                return;
            }
            velocity.x += (-SPRING * offset.x - damping * velocity.x) * dt;
            velocity.y += (-SPRING * offset.y - damping * velocity.y) * dt;
            offset.x += velocity.x * dt;
            offset.y += velocity.y * dt;
        });
        const focus = dragging >= 0 ? dragging : glyphAt(lens.x, lens.y);
        if (focus >= 0 && s.selection) {
            const glyph = glyphs[focus];
            const bx1 = glyph.box.x1 + glyph.offset.x - 6, by1 = glyph.box.y1 + glyph.offset.y - 6;
            const bx2 = glyph.box.x2 + glyph.offset.x + 6, by2 = glyph.box.y2 + glyph.offset.y + 6;
            if (frame.index < 0 || frame.alpha < .02) {
                frame.x1 = bx1;
                frame.y1 = by1;
                frame.x2 = bx2;
                frame.y2 = by2;
            }
            const glide = focus === dragging ? .02 : .08;
            frame.x1 = approach(frame.x1, bx1, dt, glide);
            frame.y1 = approach(frame.y1, by1, dt, glide);
            frame.x2 = approach(frame.x2, bx2, dt, glide);
            frame.y2 = approach(frame.y2, by2, dt, glide);
            frame.index = focus;
        }
        frame.alpha = approach(frame.alpha, focus >= 0 && s.selection ? 1 : 0, dt, .1);
        glyphs.forEach((glyph, i) => { const target = i === focus && i !== dragging ? 1 : 0; glyph.outline = approach(glyph.outline, target, dt, .09); if (Math.abs(glyph.outline - target) <= .002)
            glyph.outline = target; });
        render(glyphs);
        ctx.setTransform(1, 0, 0, 1, 0, 0);
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.globalAlpha = 1;
        drawFrame(s, '#196B5C');
        container.style.cursor = dragging >= 0 ? 'grabbing' : focus >= 0 && pointer.inside ? 'grab' : '';
        layer.dataset.frame = String(++frameNumber);
        raf = requestAnimationFrame(tick);
    };
    function wake() { if (!raf && running && !disposed && !document.hidden && !media.matches) {
        last = performance.now();
        raf = requestAnimationFrame(tick);
    } }
    const locate = (e: PointerEvent) => { clientPoint = { clientX: e.clientX, clientY: e.clientY }; const point = options.locate(e); pointer.x = point.x; pointer.y = point.y; };
    const onMove = (e: PointerEvent) => { if (!accepting || (captured !== null && captured !== e.pointerId))
        return; locate(e); pointer.inside = true; wake(); };
    const onLeave = () => { if (dragging >= 0)
        return; pointer.inside = false; wake(); };
    const onDown = (e: PointerEvent) => {
        if (!accepting || captured !== null || !e.isPrimary || (e.pointerType === 'mouse' && e.button !== 0))
            return;
        locate(e);
        pointer.inside = true;
        const index = glyphAt(pointer.x, pointer.y);
        press.x = pointer.x;
        press.y = pointer.y;
        press.time = performance.now();
        press.index = index;
        if (index >= 0) {
            dragging = index;
            grab.x = pointer.x - glyphs[index].offset.x;
            grab.y = pointer.y - glyphs[index].offset.y;
            captured = e.pointerId;
            container.setPointerCapture(e.pointerId);
        }
        wake();
    };
    const onUp = (e: PointerEvent) => {
        if (captured !== null && captured !== e.pointerId)
            return;
        if (dragging >= 0) {
            dragging = -1;
            release();
        }
        if (accepting && e.type === 'pointerup' && press.index >= 0 && performance.now() - press.time < 450) {
            const p = options.locate(e);
            if (Math.hypot(p.x - press.x, p.y - press.y) < 6)
                kick(press.index);
        }
        press.index = -1;
        const p = options.locate(e);
        pointer.inside = e.pointerType === 'mouse' && glyphAt(p.x, p.y) >= 0;
        wake();
    };
    const onLostCapture = () => { if (captured === null)
        return; captured = null; dragging = -1; press.index = -1; pointer.inside = false; wake(); };
    const onVisibility = () => { if (document.hidden) {
        cancelAnimationFrame(raf);
        raf = 0;
        release();
        dragging = -1;
        pointer.inside = false;
    }
    else
        wake(); };
    const onMotion = () => {
        if (media.matches) {
            cancelAnimationFrame(raf);
            raf = 0;
            release();
            dragging = -1;
            kicks.length = 0;
            glyphs.forEach(g => { g.offset.x = g.offset.y = g.velocity.x = g.velocity.y = g.outline = 0; });
            render(glyphs);
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            container.style.pointerEvents = 'none';
            layer.dataset.techState = 'static';
        }
        else {
            container.style.pointerEvents = accepting ? 'all' : 'none';
            layer.dataset.techState = accepting ? 'active' : 'exiting';
            wake();
        }
    };
    container.addEventListener('pointerenter', onMove);
    container.addEventListener('pointermove', onMove);
    container.addEventListener('pointerleave', onLeave);
    container.addEventListener('pointerdown', onDown);
    container.addEventListener('pointerup', onUp);
    container.addEventListener('pointercancel', onUp);
    container.addEventListener('lostpointercapture', onLostCapture);
    document.addEventListener('visibilitychange', onVisibility);
    media.addEventListener('change', onMotion);
    resize(layout);
    return {
        resize,
        activate() { running = accepting = true; layer.dataset.techState = 'active'; container.style.pointerEvents = 'all'; onMotion(); wake(); },
        beginExit() { accepting = false; container.style.pointerEvents = 'none'; layer.dataset.techState = 'exiting'; },
        dispose() { if (disposed)
            return; disposed = true; running = accepting = false; cancelAnimationFrame(raf); release(); container.style.pointerEvents = 'none'; container.style.cursor = ''; ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, canvas.width, canvas.height); layer.dataset.techState = 'stopped'; container.removeEventListener('pointerenter', onMove); container.removeEventListener('pointermove', onMove); container.removeEventListener('pointerleave', onLeave); container.removeEventListener('pointerdown', onDown); container.removeEventListener('pointerup', onUp); container.removeEventListener('pointercancel', onUp); container.removeEventListener('lostpointercapture', onLostCapture); document.removeEventListener('visibilitychange', onVisibility); media.removeEventListener('change', onMotion); }
    };
}

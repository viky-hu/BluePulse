import { INTRO_COLORS, INTRO_COPY, type ReportGeometry } from "./intro-config";
import { createTechTextEngine, type TechGlyph, type TechGlyphLayout } from "./report-tech-engine";
const NS = "http://www.w3.org/2000/svg";
const TEXT = INTRO_COPY.title;
const create = <K extends keyof SVGElementTagNameMap>(tag: K, attrs: Record<string, string | number> = {}) => {
    const node = document.createElementNS(NS, tag);
    for (const [key, value] of Object.entries(attrs))
        node.setAttribute(key, String(value));
    return node;
};
type GlyphNodes = {
    source: SVGTextElement;
    mask: SVGMaskElement;
    groups: SVGGElement[];
    fills: SVGUseElement[];
    outlines: SVGUseElement[];
    ghosts: SVGUseElement[];
};
/** SVG is the layout truth. The upstream engine never fits or repositions the word. */
export function createReportTechText(root: HTMLElement, scene: SVGSVGElement) {
    const find = <T extends Element>(selector: string) => root.querySelector<T>(selector)!;
    const measure = find<SVGTextElement>("[data-report-measure]");
    const definitions = find<SVGGElement>("[data-tech-definitions]");
    const upper = find<SVGGElement>("[data-tech-upper]");
    const lower = find<SVGGElement>("[data-tech-lower]");
    const layer = find<SVGGElement>("[data-tech-layer]");
    const hit = find<SVGRectElement>("[data-tech-hit]");
    const canvas = find<HTMLCanvasElement>("[data-tech-canvas]");
    const nodes = new Map<number, GlyphNodes>();
    const probe = document.createElement("canvas").getContext("2d");
    let engine: ReturnType<typeof createTechTextEngine> = null;
    let disposed = false, settled = false;
    const render = (glyphs: TechGlyph[]) => {
        for (const glyph of glyphs) {
            const row = nodes.get(glyph.index)!;
            const moved = Math.hypot(glyph.offset.x, glyph.offset.y);
            row.groups.forEach(group => {
                group.setAttribute("transform", `translate(${glyph.offset.x} ${glyph.offset.y})`);
                group.dataset.offsetY = String(glyph.offset.y);
            });
            row.fills.forEach(fill => fill.setAttribute("opacity", String(1 - glyph.outline)));
            row.outlines.forEach(outline => outline.setAttribute("opacity", String(glyph.outline)));
            row.ghosts.forEach(ghost => ghost.setAttribute("opacity", String(moved > 1 ? Math.min(1, moved / 24) * .55 : 0)));
        }
    };
    const prepare = (geometry: ReportGeometry) => {
        if (disposed || !probe)
            return;
        const { title, viewportWidth: width, viewportHeight: height } = geometry;
        measure.setAttribute("x", String(title.centerX));
        measure.setAttribute("y", String(title.centerY));
        measure.setAttribute("font-size", String(title.fontSize));
        const font = getComputedStyle(measure);
        probe.font = `${font.fontWeight} ${title.fontSize}px ${font.fontFamily}`;
        probe.letterSpacing = "0px";
        // Derive the resolved alphabetic baseline from SVG itself. getBBox has font-box
        // metrics, so use its DIFFERENCE, rather than treating that box as an ink box.
        const alphabetic = measure.cloneNode(true) as SVGTextElement;
        alphabetic.removeAttribute("id");
        alphabetic.removeAttribute("data-report-measure");
        alphabetic.setAttribute("dominant-baseline", "alphabetic");
        definitions.append(alphabetic);
        const baseline = title.centerY + measure.getBBox().y - alphabetic.getBBox().y;
        alphabetic.remove();
        const layout: TechGlyphLayout[] = [];
        Array.from(TEXT).forEach((char, index) => {
            if (!char.trim())
                return;
            const x = measure.getStartPositionOfChar(index).x;
            const ink = probe.measureText(char);
            layout.push({ char, index, x, baseline, box: { x1: x - ink.actualBoundingBoxLeft, x2: x + ink.actualBoundingBoxRight, y1: baseline - ink.actualBoundingBoxAscent, y2: baseline + ink.actualBoundingBoxDescent } });
            let row = nodes.get(index);
            if (!row) {
                const id = `${measure.id}-glyph-${index}`, maskId = `${id}-mask`;
                const source = create("text", { id, "text-anchor": "start", "dominant-baseline": "alphabetic" });
                source.textContent = char;
                source.setAttribute("class", measure.getAttribute("class") ?? "");
                const mask = create("mask", { id: maskId, maskUnits: "userSpaceOnUse", "mask-type": "luminance" });
                mask.append(create("rect", { fill: "white" }), create("use", { href: `#${id}`, fill: "black" }));
                definitions.append(source, mask);
                row = { source, mask, groups: [], fills: [], outlines: [], ghosts: [] };
                for (const target of [upper, lower]) {
                    const fill = create("use", { href: `#${id}`, fill: INTRO_COLORS.reportLine, "data-tech-fill": "" });
                    const outline = create("use", { href: `#${id}`, fill: "none", stroke: INTRO_COLORS.reportLine, "stroke-width": 3, "stroke-dasharray": "4 2", "stroke-linejoin": "round", "stroke-linecap": "butt", mask: `url(#${maskId})`, opacity: 0, "data-tech-outline": "" });
                    const ghost = outline.cloneNode(true) as SVGUseElement;
                    ghost.removeAttribute("data-tech-outline");
                    const group = create("g");
                    if (target === upper)
                        group.setAttribute("data-tech-glyph", String(index));
                    group.append(fill, outline);
                    target.append(ghost, group);
                    row.groups.push(group);
                    row.fills.push(fill);
                    row.outlines.push(outline);
                    row.ghosts.push(ghost);
                }
                nodes.set(index, row);
            }
            row.source.setAttribute("x", String(x));
            row.source.setAttribute("y", String(baseline));
            row.source.setAttribute("font-size", String(title.fontSize));
            const box = layout[layout.length - 1].box;
            const maskBounds = { x: box.x1 - 8, y: box.y1 - 8, width: box.x2 - box.x1 + 16, height: box.y2 - box.y1 + 16 };
            for (const [name, value] of Object.entries(maskBounds)) {
                row.mask.setAttribute(name, String(value));
                row.mask.firstElementChild!.setAttribute(name, String(value));
            }
        });
        const left = Math.min(...layout.map(g => g.box.x1)), right = Math.max(...layout.map(g => g.box.x2));
        const top = Math.min(...layout.map(g => g.box.y1)), bottom = Math.max(...layout.map(g => g.box.y2));
        hit.setAttribute("x", String(left - 28));
        hit.setAttribute("y", String(top - 24));
        hit.setAttribute("width", String(right - left + 56));
        hit.setAttribute("height", String(bottom - top + 48));
        const next = { width, height, size: title.fontSize, left, right, top, bottom, glyphs: layout };
        if (engine)
            engine.resize(next);
        else
            engine = createTechTextEngine({ canvas, hit, layer, layout: next, render, locate: event => {
                    const matrix = scene.getScreenCTM();
                    return matrix ? new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse()) : { x: event.clientX, y: event.clientY };
                } });
        // The same SVG instances are used for entry, stable interactions and fade-out.
        root.querySelectorAll<SVGUseElement>("[data-report-fallback]").forEach(node => { node.style.display = "none"; });
    };
    return {
        prepare,
        get settled() { return settled; },
        settle() {
            settled = true;
            find<SVGGElement>("[data-report-upper-wrapper]").removeAttribute("clip-path");
            find<SVGGElement>("[data-report-lower-wrapper]").style.visibility = "hidden";
        },
        activate() { if (!disposed)
            engine?.activate(); },
        beginExit() { engine?.beginExit(); },
        dispose() { if (disposed)
            return; disposed = true; engine?.dispose(); },
    };
}

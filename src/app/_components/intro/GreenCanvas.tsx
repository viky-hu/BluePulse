import type { ReportGeometry } from "./intro-config";

interface GreenCanvasProps {
  geometry: ReportGeometry;
  fill: string;
  accentColor: string;
}

export function getGreenCornerPaths(
  x: number,
  top: number,
  width: number,
  bottom: number,
  isMobile: boolean,
): [string, string, string, string] {
  const inset = isMobile ? 10 : 16;
  const arm = isMobile ? 11 : 16;
  const left = x + inset;
  const right = Math.max(left, x + width - inset);
  const topY = top + inset;
  const bottomY = Math.max(topY, bottom - inset);

  return [
    `M ${left} ${topY + arm} L ${left} ${topY} L ${left + arm} ${topY}`,
    `M ${right - arm} ${topY} L ${right} ${topY} L ${right} ${topY + arm}`,
    `M ${left} ${bottomY - arm} L ${left} ${bottomY} L ${left + arm} ${bottomY}`,
    `M ${right - arm} ${bottomY} L ${right} ${bottomY} L ${right} ${bottomY - arm}`,
  ];
}

export function GreenCanvas({ geometry, fill, accentColor }: GreenCanvasProps) {
  const safeProgress = 0;
  const topDistance = geometry.green.centerY - geometry.green.top;
  const bottomDistance = geometry.green.bottom - geometry.green.centerY;
  const corners = getGreenCornerPaths(
    geometry.green.x,
    geometry.green.top,
    geometry.green.width,
    geometry.green.bottom,
    geometry.viewportWidth <= 768,
  );

  return (
    <g pointerEvents="none">
      <rect
        data-report-green
        x={geometry.green.x}
        y={geometry.green.centerY - topDistance * safeProgress}
        width={geometry.green.width}
        height={(topDistance + bottomDistance) * safeProgress}
        fill={fill}
        pointerEvents="none"
      />
      <g
        data-report-green-accents
        fill="none"
        stroke={accentColor}
        strokeWidth="1.6"
        strokeLinecap="square"
        opacity="0"
      >
        {corners.map((d, index) => (
          <path key={index} data-report-green-corner={index} d={d} opacity="0.38" />
        ))}
      </g>
    </g>
  );
}

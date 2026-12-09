import { INTRO_COPY, type ReportGeometry } from "./intro-config";
import styles from "./intro.module.css";

interface LatestReportTitleProps {
  geometry: ReportGeometry;
  upperClipId: string;
  lowerClipId: string;
  titleColor: string;
  subtitleColor: string;
  titleId: string;
}

export function LatestReportTitle({
  geometry,
  upperClipId,
  lowerClipId,
  titleColor,
  subtitleColor,
  titleId,
}: LatestReportTitleProps) {
  return (
    <g data-report-title-scene className={styles.reportScene}>
      <defs>
        <text
          id={titleId}
          data-report-measure
          className={styles.reportTitle}
          x={geometry.title.centerX}
          y={geometry.title.centerY}
          fontSize={geometry.title.fontSize}
          fill={titleColor}
          textAnchor="middle"
          dominantBaseline="middle"
        >
          {INTRO_COPY.title}
        </text>
        <g data-tech-definitions />
      </defs>
      <g clipPath={`url(#${upperClipId})`} data-report-title data-report-upper-wrapper>
        <g data-report-title-upper>
          <use data-report-fallback href={`#${titleId}`} />
          <g data-tech-upper />
        </g>
      </g>
      <g clipPath={`url(#${lowerClipId})`} data-report-title data-report-lower-wrapper>
        <g data-report-title-lower>
          <use data-report-fallback href={`#${titleId}`} />
          <g data-tech-lower />
        </g>
      </g>
      <g data-tech-layer data-tech-state="waiting">
        <foreignObject x="0" y="0" width={geometry.viewportWidth} height={geometry.viewportHeight} className={styles.techCanvasHost}>
          <canvas data-tech-canvas className={styles.techCanvas} />
        </foreignObject>
        <rect data-tech-hit className={styles.techHit} fill="transparent" />
      </g>
      <text
        data-report-subtitle
        className={styles.reportSubtitle}
        x={geometry.subtitle.centerX}
        y={geometry.subtitle.y}
        fontSize={geometry.subtitle.fontSize}
        fill={subtitleColor}
        textAnchor="middle"
        dominantBaseline="middle"
      >
        {INTRO_COPY.subtitleLines.map((line, index) => (
          <tspan
            key={line}
            data-report-subtitle-line={index}
            x={geometry.subtitle.centerX}
            dy={index === 0 ? 0 : geometry.subtitle.lineHeight}
          >
            {line}
          </tspan>
        ))}
      </text>
    </g>
  );
}

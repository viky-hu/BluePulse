import { INTRO_COLORS } from "./intro-config";
import {
  getWhitePaperHeadlineLines,
  getWhitePaperStapleGeometry,
  type WhitePaperLayout,
} from "./white-paper-config";
import type { WhitePaperArticle } from "./white-paper-data";
import styles from "./intro.module.css";

interface WhitePaperProps {
  article: WhitePaperArticle;
  layout: WhitePaperLayout;
  surfaceWidth?: number;
  shadowFilterId?: string;
  paperFill?: string;
  animated?: boolean;
  renderSurface?: boolean;
}

const SECONDARY_BODY_LINE_LENGTHS = [0.88, 0.64, 0.76, 0.48];
const P0_BODY_LINE_LENGTHS = [0.88, 0.72, 0.54];

function clamp(value: number, min: number, max: number) {
  return Math.min(Math.max(value, min), max);
}

function truncateMetadataSource(
  date: string,
  source: string,
  maxWidth: number,
  fontSize: number,
): string {
  const separatorWidth = fontSize * 1.4;
  const dateWidth = Array.from(date).length * fontSize * 0.58;
  const available = maxWidth - dateWidth - separatorWidth;
  if (available < fontSize * 2) return "";
  const chars = Array.from(source);
  const maxChars = Math.floor(available / (fontSize * 0.96));
  if (chars.length <= maxChars) return source;
  return `${chars.slice(0, Math.max(maxChars - 1, 1)).join("")}…`;
}

export function WhitePaper({
  article,
  layout,
  surfaceWidth,
  shadowFilterId,
  paperFill = "#FDFDFD",
  animated = true,
  renderSurface = true,
}: WhitePaperProps) {
  const isP0 = article.id === "p0";
  const contentWidth = Math.max(surfaceWidth ?? layout.width, 1);
  const padding = clamp(contentWidth * 0.1, 4, 18);
  const innerWidth = Math.max(contentWidth - padding * 2, 16);
  const dateFontSize = clamp(contentWidth * 0.032, 7, 14);
  const headlineFontSize = clamp(contentWidth * 0.085, 9, 24);
  const headlineLineHeight = headlineFontSize * 1.03;
  const headlineLines = getWhitePaperHeadlineLines(
    article.title,
    Math.max(innerWidth, headlineFontSize * 2),
    headlineFontSize,
  );
  const dateY = layout.height * 0.125;
  const headlineY = layout.height * 0.2;
  const bodyLineGap = layout.height * 0.028;
  const bodyStartY = Math.min(
    layout.height * 0.36,
    headlineY + headlineLineHeight * headlineLines.length + layout.height * 0.035,
  );
  const bodyStrokeWidth = clamp(contentWidth * 0.006, 1.4, 2.8);
  const bodyLengths = isP0 ? P0_BODY_LINE_LENGTHS : SECONDARY_BODY_LINE_LENGTHS;
  const staple = getWhitePaperStapleGeometry(layout.width);
  const contentClassName = styles.paperContent;
  const sourceLabel = article.source
    ? truncateMetadataSource(article.date, article.source, innerWidth, dateFontSize)
    : "";

  return (
    <g
      className={`${styles.paperMotionLayer}${animated ? ` ${styles.paperMotionLayerAnimated}` : ""}`}
      data-white-paper={article.id}
      data-white-paper-secondary={animated ? article.id : undefined}
      data-entry-x={layout.entryX}
    >
      <g
        className={styles.paperGroup}
        transform={`translate(${layout.x} ${layout.y}) rotate(${layout.rotation})`}
      >
        {renderSurface ? (
          <rect
            className={styles.paperSurface}
            data-white-paper-surface={article.id}
            x="0"
            y="0"
            width={contentWidth}
            height={layout.height}
            fill={paperFill}
            filter={shadowFilterId ? `url(#${shadowFilterId})` : undefined}
          />
        ) : null}

        <rect
          data-white-paper-top-rule={article.id}
          x="0"
          y="0"
          width={contentWidth}
          height={isP0 ? 2.6 : 2}
          fill={INTRO_COLORS.reportAccent}
          opacity={isP0 ? 0 : 0.68}
          pointerEvents="none"
        />

        <g
          className={styles.paperStaple}
          data-white-paper-staple={article.id}
          aria-hidden="true"
        >
          <line
            data-white-paper-staple-line={article.id}
            {...staple}
          />
        </g>

        <g
          className={contentClassName}
          data-white-paper-content={article.id}
          data-content-entry-x={layout.contentEntryX}
        >
          <text
            className={styles.paperDate}
            data-white-paper-date={article.id}
            x={padding}
            y={dateY}
            fontSize={dateFontSize}
          >
            {sourceLabel ? (
              <>
                <tspan>{`${article.date}  ·  `}</tspan>
                <tspan className={styles.paperSource}>{sourceLabel}</tspan>
              </>
            ) : (
              article.date
            )}
          </text>
          <g
            className={styles.paperHeadline}
            data-white-paper-headline={article.id}
          >
            {headlineLines.map((line, index) => (
              <text
                key={`${article.id}-headline-${index}`}
                x={padding}
                y={headlineY + index * headlineLineHeight}
                fontSize={headlineFontSize}
              >
                {line}
              </text>
            ))}
          </g>
          <g
            className={styles.paperBody}
            data-white-paper-body={article.id}
            aria-hidden="true"
          >
            {bodyLengths.map((length, index) => {
              const y = bodyStartY + index * bodyLineGap;
              return (
                <line
                  className={styles.paperBodyLine}
                  data-white-paper-body-line={article.id}
                  key={`${article.id}-body-${index}`}
                  x1={padding}
                  x2={padding + innerWidth * length}
                  y1={y}
                  y2={y}
                  strokeWidth={bodyStrokeWidth}
                />
              );
            })}
          </g>
        </g>
      </g>
    </g>
  );
}

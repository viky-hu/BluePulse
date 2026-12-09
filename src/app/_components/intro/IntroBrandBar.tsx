import Image from "next/image";
import { INTRO_COPY, type BrandGeometry } from "./intro-config";
import styles from "./intro.module.css";

interface IntroBrandBarProps {
  geometry: BrandGeometry;
}

/** Top-left identity lockup reusing the canonical qlxf crest and Pulse C-wave wordmark. */
export function IntroBrandBar({ geometry }: IntroBrandBarProps) {
  return (
    <header
      className={`${styles.brandBar}${geometry.compact ? ` ${styles.brandBarCompact}` : ""}`}
      data-intro-brand
      style={{
        left: geometry.left,
        top: geometry.top,
        height: geometry.height,
        maxWidth: geometry.maxWidth,
      }}
      aria-label={INTRO_COPY.srHeading}
    >
      <span className={styles.brandWordmark} aria-hidden="true">
        <Image
          className={styles.brandMark}
          src="/logo.svg"
          alt=""
          width={3621}
          height={4252}
          loading="eager"
          unoptimized
        />
        <Image
          className={styles.brandLettering}
          src="/pulse-wordmark.svg"
          alt=""
          width={528}
          height={144}
          loading="eager"
          unoptimized
        />
      </span>
      <span className={styles.brandDivider} aria-hidden="true" />
      <span className={styles.brandTagline}>{INTRO_COPY.brandTagline}</span>
    </header>
  );
}

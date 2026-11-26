import styles from "./feed.module.css";

export function RequestErrorDetails({ message }: { message?: string | null }) {
  if (!message?.trim()) return null;
  return <details className={styles.errorDetails}>
    <summary>技术详情</summary>
    <p>{message}</p>
  </details>;
}

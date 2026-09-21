import { BiInfoCircle } from 'react-icons/bi';
import type { ReactNode } from 'react';
import './PageHint.css';

interface PageHintProps {
  children: ReactNode;
  className?: string;
}

/** Краткое пояснение назначения страницы под навигацией. */
export function PageHint({ children, className }: PageHintProps) {
  return (
    <aside
      className={['page-hint', className].filter(Boolean).join(' ')}
      role="note"
      aria-label="Назначение раздела"
    >
      <BiInfoCircle className="page-hint-icon" size={18} aria-hidden />
      <p className="page-hint-text">{children}</p>
    </aside>
  );
}

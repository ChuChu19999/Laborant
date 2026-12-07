import { reportMonitoringClientError } from '@/entities/Monitoring';
import { loadMainLoadingAnimation } from '@/shared/assets';
import { ErrorCard } from '@/shared/ui/ErrorCard';
import { ReactErrorBoundary } from '@/shared/ui/ReactErrorBoundary';
import type { ErrorInfo, ReactNode } from 'react';

interface AppErrorBoundaryProps {
  children: ReactNode;
}

const CHUNK_RELOAD_KEY = 'laborant_chunk_reload_at';

const isChunkLoadError = (error: Error): boolean =>
  /Failed to fetch dynamically imported module|error loading dynamically imported module|Importing a module script failed/i.test(
    error.message
  );

const handleRenderError = (error: Error, errorInfo: ErrorInfo) => {
  if (isChunkLoadError(error)) {
    const lastReload = Number(sessionStorage.getItem(CHUNK_RELOAD_KEY) ?? '0');
    if (Date.now() - lastReload >= 10_000) {
      sessionStorage.setItem(CHUNK_RELOAD_KEY, String(Date.now()));
      window.location.reload();
      return;
    }
  }
  const stack = [error.stack, errorInfo.componentStack].filter(Boolean).join('\n');
  reportMonitoringClientError('critical', error.message, stack);
};

/** Перехватывает ошибки рендера и отправляет их в мониторинг. */
export const AppErrorBoundary = ({ children }: AppErrorBoundaryProps) => {
  return (
    <ReactErrorBoundary
      onError={handleRenderError}
      fallback={
        <ErrorCard
          title="Ошибка интерфейса"
          text="Произошла ошибка отображения страницы. Обновите страницу."
          loadAnimation={loadMainLoadingAnimation}
        />
      }
    >
      {children}
    </ReactErrorBoundary>
  );
};

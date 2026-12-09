import { useState } from 'react';
import { loadAccessDeniedAnimation } from '@/shared/assets';
import { Button } from '@/shared/ui/Button';
import { ErrorCard } from '@/shared/ui/ErrorCard';
import './AccessDeniedPage.css';

interface AccessDeniedPageProps {
  onRetryLogin?: () => void;
}

const AccessDeniedPage = ({ onRetryLogin }: AccessDeniedPageProps) => {
  const [retryStarted, setRetryStarted] = useState(false);

  const retryDisabled = !onRetryLogin || retryStarted;

  const handleRetry = () => {
    if (retryDisabled) {
      return;
    }
    setRetryStarted(true);
    onRetryLogin();
  };

  return (
    <div className="access-denied-page">
      <ErrorCard
        title="Отказ в доступе"
        text="Вам отказано в доступе"
        loadAnimation={loadAccessDeniedAnimation}
        actions={
          onRetryLogin ? (
            <Button type="primary" disabled={retryDisabled} onClick={handleRetry}>
              Повторить вход
            </Button>
          ) : null
        }
      />
    </div>
  );
};

export default AccessDeniedPage;

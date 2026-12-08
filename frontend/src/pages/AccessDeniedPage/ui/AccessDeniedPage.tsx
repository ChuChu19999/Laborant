import { useEffect, useState } from 'react';
import { loadAccessDeniedAnimation } from '@/shared/assets';
import { isLoginLockHeld, LOGIN_LOCK_STORAGE_KEY } from '@/shared/lib/auth';
import { Button } from '@/shared/ui/Button';
import { ErrorCard } from '@/shared/ui/ErrorCard';
import './AccessDeniedPage.css';

interface AccessDeniedPageProps {
  onRetryLogin?: () => void;
}

const AccessDeniedPage = ({ onRetryLogin }: AccessDeniedPageProps) => {
  const [retryStarted, setRetryStarted] = useState(false);
  const [lockHeld, setLockHeld] = useState(() => isLoginLockHeld());

  useEffect(() => {
    const syncLock = () => setLockHeld(isLoginLockHeld());
    const onStorage = (event: StorageEvent) => {
      if (event.key === LOGIN_LOCK_STORAGE_KEY) {
        syncLock();
      }
    };
    window.addEventListener('storage', onStorage);
    const timerId = window.setInterval(syncLock, 1000);
    return () => {
      window.removeEventListener('storage', onStorage);
      window.clearInterval(timerId);
    };
  }, []);

  const retryDisabled = !onRetryLogin || retryStarted || lockHeld;

  const handleRetry = () => {
    if (retryDisabled || isLoginLockHeld()) {
      setLockHeld(true);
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

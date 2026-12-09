import { useEffect, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { isLocalDev } from '@/shared/config';
import {
  clearAuthFailureState,
  consumeBffAuthFailedFlag,
  hadAuthenticatedSession,
  hasLoginRedirectGuard,
  isSessionExpiredFlag,
  redirectToLogin,
  SESSION_EXPIRED_EVENT,
  SESSION_EXPIRED_STORAGE_KEY,
  signalSessionExpired,
} from '@/shared/lib/auth';
import { authApi, type CurrentUserInfo } from '../api/auth';
import { authKeys } from '../api/authKeys';
import { setupAuthInterceptors } from './setupAuthInterceptors';

setupAuthInterceptors();
// Маркер с /api/auth/callback при сбое обмена code — до первого /me.
const bffAuthFailedOnLoad = consumeBffAuthFailedFlag();

interface UseAuthBootstrapReturn {
  isReady: boolean;
  needsDevLogin: boolean;
  accessDenied: boolean;
  username: string;
  markDevLoginDone: (me?: CurrentUserInfo) => void;
  retryLogin: () => void;
}

const responseStatus = (error: unknown): number | undefined => {
  if (typeof error !== 'object' || error === null || !('response' in error)) {
    return undefined;
  }
  return (error as { response?: { status?: number } }).response?.status;
};

/** Готовность auth: везде BFF cookie-сессия; в DEV без сессии — DevAuthGate. */
export const useAuthBootstrap = (): UseAuthBootstrapReturn => {
  const queryClient = useQueryClient();
  const [devLoginRequired, setDevLoginRequired] = useState(false);
  const [prodRedirectStarted, setProdRedirectStarted] = useState(false);
  // Сбой callback / mid-session expiry / возврат после неудачного login.
  const [accessDenied, setAccessDenied] = useState(bffAuthFailedOnLoad || isSessionExpiredFlag());

  const userQuery = useQuery({
    queryKey: authKeys.me(),
    queryFn: () => authApi.getMe(),
    enabled: !devLoginRequired && !prodRedirectStarted && !accessDenied,
    staleTime: 5 * 60 * 1000,
    retry: false,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  });

  useEffect(() => {
    const showAccessDenied = () => {
      setAccessDenied(true);
      setProdRedirectStarted(false);
    };
    const onExpired = () => showAccessDenied();
    const onStorage = (event: StorageEvent) => {
      if (event.key === SESSION_EXPIRED_STORAGE_KEY && event.newValue === '1') {
        showAccessDenied();
      }
    };
    window.addEventListener(SESSION_EXPIRED_EVENT, onExpired);
    window.addEventListener('storage', onStorage);
    return () => {
      window.removeEventListener(SESSION_EXPIRED_EVENT, onExpired);
      window.removeEventListener('storage', onStorage);
    };
  }, []);

  useEffect(() => {
    if (userQuery.isSuccess) {
      clearAuthFailureState();
      setAccessDenied(false);
      return;
    }
    if (!userQuery.isError) {
      return;
    }

    const status = responseStatus(userQuery.error);

    if (isLocalDev && status === 401) {
      setDevLoginRequired(true);
      return;
    }

    if (status === 401 || status === 403) {
      // Уже были в приложении / уже ходили на login / другая вкладка пометила expiry → не авто-login.
      if (hadAuthenticatedSession() || hasLoginRedirectGuard() || isSessionExpiredFlag()) {
        signalSessionExpired();
        setAccessDenied(true);
        setProdRedirectStarted(false);
        return;
      }
      // Холодный вход без сессии — один редирект на OIDC.
      setProdRedirectStarted(true);
      redirectToLogin();
      return;
    }

    // IdP/сеть/503.
    setAccessDenied(true);
    setProdRedirectStarted(false);
  }, [userQuery.isSuccess, userQuery.isError, userQuery.error]);

  const markDevLoginDone = (me?: CurrentUserInfo) => {
    // /me уже успешен внутри DevAuthGate — кладём в кэш, без второго полноэкранного лоадера.
    if (me) {
      queryClient.setQueryData(authKeys.me(), me);
    }
    clearAuthFailureState();
    setDevLoginRequired(false);
  };

  const retryLogin = () => {
    // Не снимаем accessDenied до ухода со страницы: иначе мелькнёт /me и LoadingPage.
    // force: сбросить login-lock / session_expired / guard — иначе кнопка «Повторить вход» молчит.
    redirectToLogin({ force: true });
  };

  const waitingProdRedirect =
    prodRedirectStarted ||
    (!isLocalDev && !accessDenied && userQuery.isError && responseStatus(userQuery.error) === 401);

  // isLoading (v5) = первый запрос без данных. isFetching на фоне не трогаем UI:
  // иначе refetch /me размонтирует приложение и снова крутит LoadingPage ~2с.
  const isReady =
    !waitingProdRedirect && !accessDenied && (devLoginRequired || !userQuery.isLoading);

  return {
    isReady,
    needsDevLogin: devLoginRequired,
    accessDenied,
    username: userQuery.data?.full_name ?? '',
    markDevLoginDone,
    retryLogin,
  };
};

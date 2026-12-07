import { API_URL } from '@/shared/config';

const LOGIN_REDIRECT_GUARD_KEY = 'laborant_bff_login_redirect';
const BFF_AUTH_QUERY_KEY = 'bff_auth';

/** Собрать return_to для BFF login (полный URL текущей страницы SPA без служебных query). */
export const buildReturnTo = (): string => {
  const url = new URL(window.location.href);
  url.searchParams.delete(BFF_AUTH_QUERY_KEY);
  return url.toString();
};

/** Сбросить анти-цикл после успешного /me. */
export const clearLoginRedirectGuard = (): void => {
  try {
    sessionStorage.removeItem(LOGIN_REDIRECT_GUARD_KEY);
  } catch {
    // ignore
  }
};

/** Уже уходили на login в этой вкладке (вернулись без сессии / IdP недоступен). */
export const hasLoginRedirectGuard = (): boolean => {
  try {
    return sessionStorage.getItem(LOGIN_REDIRECT_GUARD_KEY) === '1';
  } catch {
    return false;
  }
};

/**
 * Callback вернул SPA с ?bff_auth=failed — убрать маркер из адреса.
 * Guard уже стоит: bootstrap покажет AccessDenied + «Повторить вход».
 */
export const consumeBffAuthFailedFlag = (): boolean => {
  const url = new URL(window.location.href);
  if (url.searchParams.get(BFF_AUTH_QUERY_KEY) !== 'failed') {
    return false;
  }
  url.searchParams.delete(BFF_AUTH_QUERY_KEY);
  window.history.replaceState(window.history.state, '', url.toString());
  return true;
};

/** Редирект на BFF OIDC login один раз (иначе Loading ↔ 401 зацикливаются). */
export const redirectToLogin = (): void => {
  if (hasLoginRedirectGuard()) {
    return;
  }
  try {
    sessionStorage.setItem(LOGIN_REDIRECT_GUARD_KEY, '1');
  } catch {
    // ignore
  }

  const path = window.location.pathname;
  if (path.includes('/api/auth/login') || path.includes('/api/auth/callback')) {
    return;
  }

  const returnTo = encodeURIComponent(buildReturnTo());
  window.location.replace(`${API_URL}/api/auth/login?return_to=${returnTo}`);
};

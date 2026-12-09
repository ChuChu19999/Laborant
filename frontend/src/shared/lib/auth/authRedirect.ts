import { API_URL } from '@/shared/config';

const LOGIN_REDIRECT_GUARD_KEY = 'laborant_bff_login_redirect';
const BFF_AUTH_QUERY_KEY = 'bff_auth';
export const SESSION_EXPIRED_STORAGE_KEY = 'laborant_bff_session_expired';
const WAS_AUTHENTICATED_KEY = 'laborant_bff_was_authenticated';
export const LOGIN_LOCK_STORAGE_KEY = 'laborant_bff_login_lock';
const LOGIN_LOCK_TTL_MS = 60_000;
export const SESSION_EXPIRED_EVENT = 'laborant:session-expired';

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

const setLoginRedirectGuard = (): void => {
  try {
    sessionStorage.setItem(LOGIN_REDIRECT_GUARD_KEY, '1');
  } catch {
    // ignore
  }
};

/** Была успешная BFF-сессия в этом браузере. */
export const markAuthenticated = (): void => {
  try {
    localStorage.setItem(WAS_AUTHENTICATED_KEY, '1');
  } catch {
    // ignore
  }
};

export const clearAuthenticatedMark = (): void => {
  try {
    localStorage.removeItem(WAS_AUTHENTICATED_KEY);
  } catch {
    // ignore
  }
};

export const hadAuthenticatedSession = (): boolean => {
  try {
    return localStorage.getItem(WAS_AUTHENTICATED_KEY) === '1';
  } catch {
    return false;
  }
};

export const isSessionExpiredFlag = (): boolean => {
  try {
    return localStorage.getItem(SESSION_EXPIRED_STORAGE_KEY) === '1';
  } catch {
    return false;
  }
};

export const clearSessionExpiredFlag = (): void => {
  try {
    localStorage.removeItem(SESSION_EXPIRED_STORAGE_KEY);
  } catch {
    // ignore
  }
};

/** Сообщить всем вкладкам: сессия потеряна → AccessDenied, без авто-login. */
export const signalSessionExpired = (): void => {
  try {
    localStorage.setItem(SESSION_EXPIRED_STORAGE_KEY, '1');
  } catch {
    // ignore
  }
  window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
};

/** Login уже начат в другой (или этой) вкладке — не слать второй authorize. */
export const isLoginLockHeld = (): boolean => {
  try {
    const raw = localStorage.getItem(LOGIN_LOCK_STORAGE_KEY);
    if (!raw) {
      return false;
    }
    const ts = Number(raw);
    return Number.isFinite(ts) && Date.now() - ts < LOGIN_LOCK_TTL_MS;
  } catch {
    return false;
  }
};

const tryAcquireLoginLock = (): boolean => {
  try {
    if (isLoginLockHeld()) {
      return false;
    }
    localStorage.setItem(LOGIN_LOCK_STORAGE_KEY, String(Date.now()));
    return true;
  } catch {
    return true;
  }
};

export const clearLoginLock = (): void => {
  try {
    localStorage.removeItem(LOGIN_LOCK_STORAGE_KEY);
  } catch {
    // ignore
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

/** Сбросить флаги после успешного /me. */
export const clearAuthFailureState = (): void => {
  clearLoginRedirectGuard();
  clearSessionExpiredFlag();
  clearLoginLock();
  markAuthenticated();
};

export interface RedirectToLoginOptions {
  /** Явный «Повторить вход»: сбросить lock/guard и всегда уйти на authorize. */
  force?: boolean;
}

/**
 * Редирект на BFF OIDC login один раз на браузер (localStorage lock) и вкладку (sessionStorage).
 * Без force: если lock/guard заняты — только AccessDenied, без второго authorize.
 * С force (кнопка «Повторить вход»): очистить антишторм и начать новый login.
 */
export const redirectToLogin = (options?: RedirectToLoginOptions): void => {
  const force = options?.force === true;

  if (force) {
    clearLoginLock();
    clearLoginRedirectGuard();
    clearSessionExpiredFlag();
  } else if (!tryAcquireLoginLock()) {
    signalSessionExpired();
    return;
  } else if (hasLoginRedirectGuard()) {
    signalSessionExpired();
    return;
  }

  if (force) {
    try {
      localStorage.setItem(LOGIN_LOCK_STORAGE_KEY, String(Date.now()));
    } catch {
      // ignore
    }
  }

  setLoginRedirectGuard();

  const path = window.location.pathname;
  if (path.includes('/api/auth/login') || path.includes('/api/auth/callback')) {
    return;
  }

  const returnTo = encodeURIComponent(buildReturnTo());
  window.location.replace(`${API_URL}/api/auth/login?return_to=${returnTo}`);
};

// Полифилл для Web Crypto API (нужен для Keycloak в HTTP контексте)
// Keycloak JS 26+ требует Web Crypto API, который доступен только в HTTPS или localhost
import { Crypto } from '@peculiar/webcrypto';
import '@ant-design/v5-patch-for-react-19';
import './index.css';
import { createRoot } from 'react-dom/client';
import App from './App';

const CHUNK_RELOAD_KEY = 'laborant_chunk_reload_at';

/** После деплоя старый tab тянет удалённый chunk — один reload за свежим index.html. */
window.addEventListener('vite:preloadError', event => {
  const lastReload = Number(sessionStorage.getItem(CHUNK_RELOAD_KEY) ?? '0');
  if (Date.now() - lastReload < 10_000) {
    return;
  }
  sessionStorage.setItem(CHUNK_RELOAD_KEY, String(Date.now()));
  event.preventDefault();
  window.location.reload();
});

if (!window.crypto || !window.crypto.subtle) {
  const webCrypto = new Crypto();
  if (!window.crypto) {
    (window as Window & { crypto: Crypto }).crypto = webCrypto;
  } else if (!window.crypto.subtle) {
    (window.crypto as Crypto & { subtle: SubtleCrypto }).subtle = webCrypto.subtle;
  }
}

if (!window.crypto.randomUUID) {
  window.crypto.randomUUID = function (): `${string}-${string}-${string}-${string}-${string}` {
    const uuid = 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (c) {
      const r = (Math.random() * 16) | 0;
      const v = c === 'x' ? r : (r & 0x3) | 0x8;
      return v.toString(16);
    });
    return uuid as `${string}-${string}-${string}-${string}-${string}`;
  };
}

const rootElement = document.getElementById('root');
if (rootElement) {
  createRoot(rootElement).render(<App />);
}

import { useEffect, useRef, useState } from 'react';

function keysSignature(keys: string[]): string {
  return keys.join('\0');
}

/** Ключи раскрытых карточек: новая карточка открывается, массовая подстановка и сворачивание секций закрывают все. */
export function useCollapsibleItemKeys(itemKeys: string[], collapseAllSignal = 0) {
  const signature = keysSignature(itemKeys);
  const [openKeys, setOpenKeys] = useState<string[]>([]);
  const prevSignatureRef = useRef(signature);
  const prevKeysRef = useRef(itemKeys);
  const prevCollapseAllSignalRef = useRef(0);

  useEffect(() => {
    if (prevSignatureRef.current === signature) {
      return;
    }

    const prevKeys = prevKeysRef.current;
    prevSignatureRef.current = signature;
    prevKeysRef.current = itemKeys;

    const prevSet = new Set(prevKeys);
    const nextSet = new Set(itemKeys);
    const added = itemKeys.filter(key => !prevSet.has(key));
    const keptCount = itemKeys.filter(key => prevSet.has(key)).length;
    const bulkReplace = prevKeys.length > 0 && keptCount === 0;

    if (bulkReplace) {
      setOpenKeys([]);
      return;
    }

    setOpenKeys(prevOpen => {
      const nextOpen = prevOpen.filter(key => nextSet.has(key));
      added.forEach(key => {
        if (!nextOpen.includes(key)) {
          nextOpen.push(key);
        }
      });
      return nextOpen;
    });
  }, [itemKeys, signature]);

  useEffect(() => {
    if (collapseAllSignal === prevCollapseAllSignalRef.current) {
      return;
    }
    prevCollapseAllSignalRef.current = collapseAllSignal;
    if (collapseAllSignal > 0) {
      setOpenKeys([]);
    }
  }, [collapseAllSignal]);

  return [openKeys, setOpenKeys] as const;
}

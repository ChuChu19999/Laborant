import { useEffect, useRef, type Dispatch, type SetStateAction } from 'react';
import { useSearchParams } from 'react-router-dom';
import { updateUrlParams } from '@/shared/lib/routing';
import type { Branch } from '@/entities/Branch';

const BRANCH_ID_PARAM = 'branchId';

export const useSamplingLocationsPanelSelection = (
  labId: number | undefined,
  deptId: number | undefined,
  branchesList: Branch[],
  selectedBranch: Branch | null,
  setSelectedBranch: Dispatch<SetStateAction<Branch | null>>
) => {
  const [searchParams, setSearchParams] = useSearchParams();

  const previousLabIdRef = useRef<number | undefined>(labId);
  const previousDeptIdRef = useRef<number | undefined>(deptId);

  const initializedRef = useRef(false);

  /**
   * true означает:
   * selectedBranch сейчас будет изменён в результате
   * синхронизации из URL.
   *
   * Следующий effect selectedBranch -> URL должен
   * пропустить этот запуск.
   */
  const syncingFromUrlRef = useRef(false);

  /**
   * ============================================================
   * 1. laboratory / department -> сброс branch
   * ============================================================
   */
  useEffect(() => {
    if (!initializedRef.current) {
      initializedRef.current = true;

      previousLabIdRef.current = labId;
      previousDeptIdRef.current = deptId;

      return;
    }

    const scopeChanged = previousLabIdRef.current !== labId || previousDeptIdRef.current !== deptId;

    if (!scopeChanged) {
      return;
    }

    previousLabIdRef.current = labId;
    previousDeptIdRef.current = deptId;

    syncingFromUrlRef.current = false;

    setSelectedBranch(null);

    if (!searchParams.has(BRANCH_ID_PARAM)) {
      return;
    }

    const newParams = updateUrlParams(searchParams, {
      [BRANCH_ID_PARAM]: undefined,
    });

    if (newParams.toString() === searchParams.toString()) {
      return;
    }

    setSearchParams(newParams, {
      replace: true,
    });
  }, [labId, deptId, searchParams, setSearchParams, setSelectedBranch]);

  /**
   * ============================================================
   * 2. URL -> selectedBranch
   * ============================================================
   *
   * ВАЖНО:
   *
   * Здесь НЕТ selectedBranch в dependency array.
   *
   * Этот effect должен реагировать только на:
   *
   * - изменение URL;
   * - загрузку / изменение branchesList.
   *
   * Изменение selectedBranch пользователем не должно
   * возвращать branch из URL.
   */
  useEffect(() => {
    if (branchesList.length === 0) {
      return;
    }

    const rawBranchId = searchParams.get(BRANCH_ID_PARAM);

    /**
     * ----------------------------------------------------------
     * В URL нет branchId
     * ----------------------------------------------------------
     */
    if (rawBranchId === null) {
      /**
       * Используем functional update, поэтому нам не нужен
       * selectedBranch в dependencies.
       */
      setSelectedBranch(current => {
        /**
         * Текущий branch всё ещё существует —
         * ничего не меняем.
         */
        if (current !== null && branchesList.some(branch => branch.id === current.id)) {
          return current;
        }

        /**
         * Текущий branch отсутствует —
         * выбираем первый.
         */
        return branchesList[0] ?? null;
      });

      return;
    }

    const urlBranchId = Number(rawBranchId);

    /**
     * Некорректный branchId.
     */
    if (!Number.isInteger(urlBranchId)) {
      return;
    }

    const branchFromUrl = branchesList.find(branch => branch.id === urlBranchId);

    /**
     * Branch ещё не загрузился.
     *
     * Не переключаемся на первый.
     */
    if (!branchFromUrl) {
      return;
    }

    /**
     * Запоминаем, что следующий selectedBranch change
     * будет вызван URL.
     */
    syncingFromUrlRef.current = true;

    setSelectedBranch(current => {
      /**
       * Уже выбран нужный branch.
       */
      if (current?.id === branchFromUrl.id) {
        syncingFromUrlRef.current = false;
        return current;
      }

      return branchFromUrl;
    });
  }, [branchesList, searchParams, setSelectedBranch]);

  /**
   * ============================================================
   * 3. selectedBranch -> URL
   * ============================================================
   */
  useEffect(() => {
    /**
     * selectedBranch был изменён эффектом URL -> selectedBranch.
     *
     * URL уже содержит правильное значение.
     */
    if (syncingFromUrlRef.current) {
      syncingFromUrlRef.current = false;
      return;
    }

    const selectedId = selectedBranch?.id ?? null;

    const currentUrlId = searchParams.get(BRANCH_ID_PARAM);

    const nextUrlId = selectedId === null ? null : String(selectedId);

    /**
     * Уже синхронизировано.
     */
    if (currentUrlId === nextUrlId) {
      return;
    }

    const newParams = updateUrlParams(searchParams, {
      [BRANCH_ID_PARAM]: selectedId === null ? undefined : String(selectedId),
    });

    /**
     * Дополнительная защита.
     */
    if (newParams.toString() === searchParams.toString()) {
      return;
    }

    setSearchParams(newParams, {
      replace: true,
    });
  }, [selectedBranch, searchParams, setSearchParams]);

  /**
   * ============================================================
   * 4. Branch удалён
   * ============================================================
   */
  const reselectAfterBranchRemoved = (removedBranchId: number) => {
    setSelectedBranch(current => {
      if (current?.id !== removedBranchId) {
        return current;
      }

      return null;
    });
  };

  return {
    reselectAfterBranchRemoved,
  };
};

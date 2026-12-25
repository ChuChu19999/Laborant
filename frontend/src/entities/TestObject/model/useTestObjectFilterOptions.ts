import { useMemo } from 'react';
import { formatTestObjectCatalogLabel } from '../lib/testObjectHints';
import { useTestObjectNames } from './useTestObjectNames';
import type { TestObjectHistoricalSource } from '../api';

export interface TestObjectFilterOption {
  value: string;
  label: string;
}

/** Опции фильтра по объектам испытаний: живые имена и исторические снимки. */
export const useTestObjectFilterOptions = (
  laboratoryId: number | undefined,
  departmentId: number | undefined,
  enabled: boolean,
  historicalSource: TestObjectHistoricalSource
) => {
  const { data: liveNames = [] } = useTestObjectNames(laboratoryId, departmentId, enabled);
  const { data: historicalNames = [] } = useTestObjectNames(
    laboratoryId,
    departmentId,
    enabled,
    'names',
    undefined,
    true,
    historicalSource
  );

  return useMemo(() => {
    const liveSet = new Set(liveNames.map(name => name.toLowerCase()));
    const names = historicalNames.length > 0 ? historicalNames : liveNames;
    return names.map(name => ({
      value: name,
      label: formatTestObjectCatalogLabel(name, !liveSet.has(name.toLowerCase())),
    }));
  }, [liveNames, historicalNames]);
};

import { keepPreviousData } from '@tanstack/react-query';
import { useAutoRefetchQuery } from '@/shared/model';
import { testObjectKeys, testObjectsApi } from '../api';

/** Имена объектов испытаний для селектов. */
export const useTestObjectNames = (
  laboratoryId: number | undefined,
  departmentId: number | undefined,
  enabled = true,
  keyVariant: 'names' | 'select' = 'names',
  branchId?: number
) => {
  const queryKey =
    keyVariant === 'select'
      ? testObjectKeys.select(laboratoryId, departmentId, branchId)
      : testObjectKeys.names(laboratoryId, departmentId, branchId);

  return useAutoRefetchQuery<string[]>(
    queryKey,
    async () => {
      if (keyVariant === 'select') {
        const items = await testObjectsApi.getTestObjectsForSelect(
          laboratoryId,
          departmentId,
          branchId
        );
        return items.map(item => item.name);
      }
      return testObjectsApi.getTestObjectNames(laboratoryId, departmentId, branchId);
    },
    { enabled: enabled && !!laboratoryId, placeholderData: keepPreviousData }
  );
};

/** Объекты испытаний с id для привязки к филиалу. */
export const useTestObjectsForSelect = (
  laboratoryId: number | undefined,
  departmentId: number | undefined,
  enabled = true,
  branchId?: number
) => {
  return useAutoRefetchQuery(
    testObjectKeys.select(laboratoryId, departmentId, branchId),
    () => testObjectsApi.getTestObjectsForSelect(laboratoryId, departmentId, branchId),
    { enabled: enabled && !!laboratoryId, placeholderData: keepPreviousData }
  );
};

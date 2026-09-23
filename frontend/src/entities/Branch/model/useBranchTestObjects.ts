import { useAutoRefetchQuery } from '@/shared/model';
import { branchKeys, branchesApi } from '../api';

/** Привязки объектов испытаний к филиалу. */
export const useBranchTestObjects = (branchId: number | undefined, enabled = true) => {
  return useAutoRefetchQuery(
    branchKeys.testObjects(branchId ?? 0),
    () => {
      if (!branchId) {
        return Promise.resolve({ items: [] });
      }
      return branchesApi.getBranchTestObjects(branchId);
    },
    { enabled: enabled && !!branchId }
  );
};

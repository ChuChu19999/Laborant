import { useEffect } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { samplingLocationKeys, samplingLocationsApi } from '@/entities/SamplingLocation/@x/Sample';
import { wellModeKeys, wellModesApi } from '@/entities/WellMode/@x/Sample';

const BRANCH_DICT_LIST_PARAMS = {
  sort_by: 'name',
  sort_order: 'asc',
} as const;

/** Prefetch мест отбора и режимов по филиалам — чтобы Select не ждал сеть при первом выборе. */
export const usePrefetchSampleBranchDictionaries = (
  branchIds: readonly number[],
  enabled = true
) => {
  const queryClient = useQueryClient();

  useEffect(() => {
    if (!enabled || branchIds.length === 0) {
      return;
    }

    for (const branchId of branchIds) {
      void queryClient.prefetchQuery({
        queryKey: samplingLocationKeys.list(branchId, BRANCH_DICT_LIST_PARAMS),
        queryFn: () => samplingLocationsApi.getSamplingLocations(branchId, BRANCH_DICT_LIST_PARAMS),
      });
      void queryClient.prefetchQuery({
        queryKey: wellModeKeys.list(branchId, BRANCH_DICT_LIST_PARAMS),
        queryFn: () => wellModesApi.getWellModes(branchId, BRANCH_DICT_LIST_PARAMS),
      });
    }
  }, [branchIds, enabled, queryClient]);
};

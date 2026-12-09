import { useMemo, useState } from 'react';
import {
  ADMIN_SAMPLING_TERMINOLOGY_LABEL,
  resolvePermissionsForScope,
  SAMPLING_TERMINOLOGY_LABELS,
  useCan,
  usePermissionsContext,
  useScopeAccess,
} from '@/entities/Role';
import { useSamplingLocationsPanelModals } from './useSamplingLocationsPanelModals';
import { useSamplingLocationsPanelNavigation } from './useSamplingLocationsPanelNavigation';
import { useSamplingLocationsPanelQueries } from './useSamplingLocationsPanelQueries';
import { useSamplingLocationsPanelSelection } from './useSamplingLocationsPanelSelection';
import type { Branch } from '@/entities/Branch';
import type { Department } from '@/entities/Department';
import type { SamplingLocation } from '@/entities/SamplingLocation';
import type { WellMode } from '@/entities/WellMode';

/** Оркестрация экрана мест отбора проб: scope, данные, selection, навигация, модалки. */
export const useSamplingLocationsPanel = (
  labId: number | undefined,
  deptId: number | undefined
) => {
  const { isAdmin, permissionsData } = usePermissionsContext();
  const { canAccessFeature } = useScopeAccess();
  const canCreate = useCan('sampling_locations', 'create', labId, deptId);
  const canUpdate = useCan('sampling_locations', 'update', labId, deptId);
  const canDelete = useCan('sampling_locations', 'delete', labId, deptId);

  const isFullAccess = isAdmin || permissionsData.is_admin;
  const scopedPermissions =
    resolvePermissionsForScope(permissionsData.scopes, labId, deptId) ||
    permissionsData.permissions;
  const terminologyLabel = isFullAccess
    ? ADMIN_SAMPLING_TERMINOLOGY_LABEL
    : SAMPLING_TERMINOLOGY_LABELS[scopedPermissions.sampling_terminology || 'well_mode'];
  const canShowPhone =
    isFullAccess || scopedPermissions.sampling_locations.visible_fields.includes('phone');
  const canShowNote =
    isFullAccess || scopedPermissions.sampling_locations.visible_fields.includes('note');
  const canShowCustomerActivityPlace =
    isFullAccess ||
    scopedPermissions.sampling_locations.visible_fields.includes('customer_activity_place');

  // selectedBranch живет здесь, чтобы queries могли зависеть от id до фильтрации списка
  const [selectedBranch, setSelectedBranch] = useState<Branch | null>(null);

  const {
    laboratories,
    laboratory,
    departments,
    branches,
    samplingLocationsData,
    isSamplingLocationsPlaceholder,
    isSamplingLocationsLoading,
    wellModesData,
    isWellModesPlaceholder,
    isWellModesLoading,
  } = useSamplingLocationsPanelQueries(labId, deptId, selectedBranch?.id);

  const departmentsList = useMemo(
    () => (departments ?? []).filter((department: Department) => !department.deleted_at),
    [departments]
  );

  const branchesList = useMemo(
    () => branches?.items?.filter(branch => !branch.deleted_at) ?? [],
    [branches?.items]
  );

  const { reselectAfterBranchRemoved } = useSamplingLocationsPanelSelection(
    labId,
    deptId,
    branchesList,
    selectedBranch,
    setSelectedBranch
  );

  // При смене филиала keepPreviousData даёт чужой список — не показываем его в UI.
  const samplingLocations = useMemo(() => {
    if (isSamplingLocationsPlaceholder) {
      return [];
    }
    return (
      samplingLocationsData?.items?.filter((location: SamplingLocation) => !location.deleted_at) ??
      []
    );
  }, [isSamplingLocationsPlaceholder, samplingLocationsData?.items]);

  const wellModes = useMemo(() => {
    if (isWellModesPlaceholder) {
      return [];
    }
    return wellModesData?.items?.filter((mode: WellMode) => !mode.deleted_at) ?? [];
  }, [isWellModesPlaceholder, wellModesData?.items]);

  const department = useMemo(() => {
    if (!deptId || !departments) return null;
    return departments.find(dept => dept.id === deptId) || null;
  }, [deptId, departments]);

  const navigation = useSamplingLocationsPanelNavigation({
    labId,
    deptId,
    laboratory,
    department,
    selectedBranch,
  });

  const modals = useSamplingLocationsPanelModals({
    onAfterDeleteBranch: reselectAfterBranchRemoved,
  });

  const laboratoriesList = laboratories?.items ?? [];

  const isInitialLoading =
    (!labId && !laboratories) ||
    (labId && !laboratory && !departments) ||
    (labId && (deptId || departmentsList.length === 0) && !branches && branchesList.length === 0);

  const pageTitle =
    (department && department.name) || (laboratory && laboratory.name) || 'Места отбора проб';

  return {
    labId,
    deptId,
    canCreate,
    canUpdate,
    canDelete,
    canShowPhone,
    canShowNote,
    canShowCustomerActivityPlace,
    canAccessFeature,
    terminologyLabel,
    selectedBranch,
    setSelectedBranch,
    laboratoriesList,
    laboratory,
    departmentsList,
    branchesList,
    samplingLocations,
    wellModes,
    isSamplingLocationsLoading,
    isSamplingLocationsPlaceholder,
    isWellModesLoading,
    isWellModesPlaceholder,
    isInitialLoading,
    pageTitle,
    navigation,
    modals,
  };
};

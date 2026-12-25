import { useMemo, useState } from 'react';
import dayjs from 'dayjs';
import 'dayjs/locale/ru';
import { formatBranchDisplay, useBranches } from '@/entities/Branch';
import { type Employee } from '@/entities/Employee';
import { useLaboratory } from '@/entities/Laboratory';
import {
  ADMIN_SAMPLING_TERMINOLOGY_LABEL,
  resolvePermissionsForScope,
  SAMPLE_OPTIONAL_FIELDS,
  SAMPLING_TERMINOLOGY_LABELS,
  usePermissionsContext,
} from '@/entities/Role';
import {
  useCreateSample,
  usePrefetchSampleBranchDictionaries,
  type SampleCreate,
  type SampleFormValues,
} from '@/entities/Sample';
import { useSampleTypesList } from '@/entities/SampleType';
import { useSamplingLocationsByBranch } from '@/entities/SamplingLocation';
import { useSelectionConditionsFields } from '@/entities/SelectionCondition';
import { useTestObjectsForSelect } from '@/entities/TestObject';
import { useTestPurposesList } from '@/entities/TestPurpose';
import { useWellModesByBranch } from '@/entities/WellMode';
import { extractErrorMessage } from '@/shared/lib/errors';
import { notify } from '@/shared/lib/notify';

dayjs.locale('ru');

const EMPTY_FORM: SampleFormValues = {
  registration_number: '',
  sample_type: undefined,
  test_object_id: undefined,
  sampling_date: null,
  receiving_date: null,
  branch_id: undefined,
  sampling_location_id: undefined,
  well: '',
  mode: undefined,
  indicators_count: undefined,
  test_object_nd: '',
  test_purpose: undefined,
};

const REQUIRED_FIELDS_MESSAGE = 'Пожалуйста, заполните все обязательные поля';

const optionalText = (value: string) => {
  const trimmed = value.trim();
  return trimmed !== '' ? trimmed : undefined;
};

export type UseCreateSampleModalParams = {
  open: boolean;
  onClose: () => void;
  onSuccess: () => void;
  laboratoryId?: number;
  departmentId?: number;
};

/** Оркестрация модалки создания пробы. */
export const useCreateSampleModal = ({
  open,
  onClose,
  onSuccess,
  laboratoryId,
  departmentId,
}: UseCreateSampleModalParams) => {
  const { isAdmin, permissionsData } = usePermissionsContext();
  const isFullAccess = isAdmin || permissionsData.is_admin;
  const scopedPermissions = useMemo(() => {
    if (isFullAccess) {
      return null;
    }
    return (
      resolvePermissionsForScope(permissionsData.scopes, laboratoryId, departmentId) ||
      permissionsData.permissions
    );
  }, [isFullAccess, permissionsData, laboratoryId, departmentId]);

  const visibleFields = useMemo(() => {
    if (isFullAccess) {
      return new Set<string>(SAMPLE_OPTIONAL_FIELDS);
    }
    return new Set(scopedPermissions?.samples.visible_fields || []);
  }, [isFullAccess, scopedPermissions]);

  const canShowNote =
    isFullAccess || Boolean(scopedPermissions?.sampling_locations.visible_fields.includes('note'));

  const terminologyLabel = isFullAccess
    ? ADMIN_SAMPLING_TERMINOLOGY_LABEL
    : SAMPLING_TERMINOLOGY_LABELS[
        scopedPermissions?.sampling_terminology ||
          permissionsData.permissions.sampling_terminology ||
          'well_mode'
      ];
  const canShow = (field: string) => visibleFields.has(field);
  const canShowBranch = canShow('branch');

  const createSampleMutation = useCreateSample();
  const [formData, setFormData] = useState<SampleFormValues>(EMPTY_FORM);
  const [addedBy, setAddedBy] = useState<Employee | null>(null);
  const [errors, setErrors] = useState<
    Partial<Record<keyof SampleFormValues | 'added_by', boolean>>
  >({});
  const [selectionConditions, setSelectionConditions] = useState<Record<string, string>>({});

  const testObjectBranchId = canShowBranch ? formData.branch_id : undefined;
  const testObjectSelectEnabled = open && (!canShowBranch || !!formData.branch_id);

  const { data: sampleTypesData } = useSampleTypesList(laboratoryId, departmentId, open);
  const { data: testPurposesData } = useTestPurposesList(laboratoryId, departmentId, open);
  const { data: testObjectOptionsData, isPlaceholderData: testObjectsPlaceholder } =
    useTestObjectsForSelect(
      laboratoryId,
      departmentId,
      testObjectSelectEnabled,
      testObjectBranchId
    );
  const testObjectOptions = (testObjectsPlaceholder ? [] : (testObjectOptionsData ?? [])).map(
    item => ({
      value: item.id,
      label: item.name,
    })
  );
  const { data: branchesData, isLoading: branchesLoading } = useBranches(
    laboratoryId,
    departmentId,
    !!laboratoryId
  );
  const branchIds = useMemo(
    () => (branchesData?.items ?? []).map(branch => branch.id),
    [branchesData?.items]
  );
  usePrefetchSampleBranchDictionaries(branchIds, open && branchIds.length > 0);

  const {
    data: samplingLocationsData,
    isLoading: locationsQueryLoading,
    isPlaceholderData: locationsPlaceholder,
  } = useSamplingLocationsByBranch(formData.branch_id, !!formData.branch_id);
  const {
    data: wellModesData,
    isLoading: wellModesQueryLoading,
    isPlaceholderData: wellModesPlaceholder,
  } = useWellModesByBranch(formData.branch_id, !!formData.branch_id);
  const locationsLoading = locationsQueryLoading || locationsPlaceholder;
  const wellModesLoading = wellModesQueryLoading || wellModesPlaceholder;
  const { data: selectionConditionsFields = [] } = useSelectionConditionsFields(
    laboratoryId,
    departmentId,
    !!laboratoryId
  );
  const { data: laboratory } = useLaboratory(laboratoryId, !!laboratoryId);
  const laboratoryName = laboratory?.full_name || '';

  const sampleTypeOptions = useMemo(
    () =>
      (sampleTypesData?.items || []).map(sampleType => ({
        value: sampleType.id,
        label: sampleType.name,
      })),
    [sampleTypesData?.items]
  );
  const testPurposeOptions = useMemo(
    () =>
      (testPurposesData?.items || []).map(testPurpose => ({
        value: testPurpose.id,
        label: testPurpose.name,
      })),
    [testPurposesData?.items]
  );
  const branchOptions = useMemo(
    () =>
      (branchesData?.items || []).map(branch => ({
        value: branch.id,
        label: formatBranchDisplay(branch, { showNote: canShowNote }),
      })),
    [branchesData?.items, canShowNote]
  );
  const samplingLocationOptions = useMemo(() => {
    if (locationsPlaceholder) {
      return [];
    }
    return (samplingLocationsData?.items || []).map(location => ({
      value: location.id,
      label: location.name,
    }));
  }, [samplingLocationsData?.items, locationsPlaceholder]);
  const wellModeOptions = useMemo(() => {
    if (wellModesPlaceholder) {
      return [];
    }
    return (wellModesData?.items || []).map(mode => ({
      value: mode.id,
      label: mode.name,
    }));
  }, [wellModesData?.items, wellModesPlaceholder]);

  const handleFieldChange = (patch: Partial<SampleFormValues>) => {
    setFormData(prev => {
      const next = { ...prev, ...patch };
      if ('branch_id' in patch && patch.branch_id !== prev.branch_id) {
        next.test_object_id = undefined;
        next.sampling_location_id = undefined;
        next.mode = undefined;
      }
      return next;
    });
    const cleared = Object.keys(patch).filter(key => errors[key as keyof SampleFormValues]);
    if (cleared.length > 0) {
      setErrors(prev => {
        const next = { ...prev };
        cleared.forEach(key => {
          next[key as keyof SampleFormValues] = false;
        });
        return next;
      });
    }
  };

  const validateForm = (): boolean => {
    const newErrors: Partial<Record<keyof SampleFormValues | 'added_by', boolean>> = {};
    if (!formData.registration_number) {
      newErrors.registration_number = true;
    }
    if (!formData.test_object_id) {
      newErrors.test_object_id = true;
    }
    if (canShowBranch && !formData.branch_id) {
      newErrors.branch_id = true;
    }
    if (
      canShow('indicators_count') &&
      (formData.indicators_count === undefined || formData.indicators_count === null)
    ) {
      newErrors.indicators_count = true;
    }
    if (!addedBy) {
      newErrors.added_by = true;
    }

    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors);
      notify.error(REQUIRED_FIELDS_MESSAGE);
      return false;
    }

    setErrors({});
    return true;
  };

  const handleSave = async () => {
    if (!validateForm()) {
      return;
    }

    const testObjectId = formData.test_object_id;
    if (testObjectId == null || laboratoryId == null) {
      return;
    }

    const processedSelectionConditions: Record<string, string> = {};
    Object.keys(selectionConditions).forEach(key => {
      const value = selectionConditions[key];
      if (value && value.trim() !== '') {
        processedSelectionConditions[key] = value.replace(',', '.');
      }
    });

    const sampleData: SampleCreate = {
      registration_number: formData.registration_number,
      sample_type: formData.sample_type || undefined,
      test_purpose: formData.test_purpose || undefined,
      test_object_id: testObjectId,
      sampling_date: formData.sampling_date
        ? dayjs(formData.sampling_date).format('YYYY-MM-DD')
        : undefined,
      receiving_date: formData.receiving_date
        ? dayjs(formData.receiving_date).format('YYYY-MM-DD')
        : undefined,
      branch_id: formData.branch_id || undefined,
      sampling_location_id: formData.sampling_location_id || undefined,
      well: formData.well || undefined,
      mode: formData.mode || undefined,
      indicators_count: canShow('indicators_count')
        ? (formData.indicators_count ?? null)
        : undefined,
      test_object_nd: optionalText(formData.test_object_nd),
      selection_conditions:
        Object.keys(processedSelectionConditions).length > 0
          ? processedSelectionConditions
          : undefined,
      added_by: addedBy?.hsnils || undefined,
      laboratory_id: laboratoryId,
      department_id: departmentId,
    };

    try {
      await createSampleMutation.mutateAsync(sampleData);
      setFormData(EMPTY_FORM);
      setAddedBy(null);
      setSelectionConditions({});
      setErrors({});
      onSuccess();
    } catch (error: unknown) {
      notify.error(extractErrorMessage(error, 'Не удалось добавить пробу'));
    }
  };

  const handleSelectionConditionChange = (field: string, value: string) => {
    setSelectionConditions(prev => ({
      ...prev,
      [field]: value === '' ? '' : value,
    }));
  };

  const handleAddedByChange = (employee: Employee | null) => {
    setAddedBy(employee);
    if (errors.added_by) {
      setErrors(prev => ({ ...prev, added_by: false }));
    }
  };

  const handleCancel = () => {
    setFormData(EMPTY_FORM);
    setAddedBy(null);
    setSelectionConditions({});
    setErrors({});
    onClose();
  };

  return {
    formData,
    errors,
    canShow,
    terminologyLabel,
    sampleTypeOptions,
    testPurposeOptions,
    testObjectOptions,
    testObjectDisabled: canShowBranch && !formData.branch_id,
    branchOptions,
    branchesLoading,
    samplingLocationOptions,
    locationsLoading,
    wellModeOptions,
    wellModesLoading,
    addedBy,
    handleAddedByChange,
    laboratoryName,
    selectionConditionsFields,
    selectionConditions,
    handleSelectionConditionChange,
    handleFieldChange,
    handleSave,
    handleCancel,
  };
};

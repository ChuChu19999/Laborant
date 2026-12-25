import { useEffect, useMemo, useState } from 'react';
import dayjs from 'dayjs';
import 'dayjs/locale/ru';
import { formatBranchDisplay, useBranches } from '@/entities/Branch';
import { useEmployeeByHsnils } from '@/entities/Employee';
import {
  ADMIN_SAMPLING_TERMINOLOGY_LABEL,
  resolvePermissionsForScope,
  SAMPLE_OPTIONAL_FIELDS,
  SAMPLING_TERMINOLOGY_LABELS,
  usePermissionsContext,
} from '@/entities/Role';
import {
  usePrefetchSampleBranchDictionaries,
  useUpdateSample,
  type Sample,
  type SampleFormValues,
  type SampleUpdate,
} from '@/entities/Sample';
import { useSampleTypesList } from '@/entities/SampleType';
import { useSamplingLocationsByBranch } from '@/entities/SamplingLocation';
import { useSelectionConditionsFields } from '@/entities/SelectionCondition';
import { formatTestObjectCatalogLabel, useTestObjectsForSelect } from '@/entities/TestObject';
import { useTestPurposesList } from '@/entities/TestPurpose';
import { useWellModesByBranch } from '@/entities/WellMode';
import { extractErrorMessage } from '@/shared/lib/errors';
import { notify } from '@/shared/lib/notify';

dayjs.locale('ru');

const REQUIRED_FIELDS_MESSAGE = 'Пожалуйста, заполните все обязательные поля';

const optionalText = (value: string) => {
  const trimmed = value.trim();
  return trimmed !== '' ? trimmed : undefined;
};

const toFormValues = (sample: Sample): SampleFormValues => ({
  registration_number: sample.registration_number,
  sample_type: sample.sample_type ?? undefined,
  test_object_id: sample.test_object_id,
  sampling_date: sample.sampling_date ? dayjs(sample.sampling_date) : null,
  receiving_date: sample.receiving_date ? dayjs(sample.receiving_date) : null,
  branch_id: sample.branch_id,
  sampling_location_id: sample.sampling_location_id,
  well: sample.well || '',
  mode: sample.mode || undefined,
  indicators_count: sample.indicators_count ?? undefined,
  test_object_nd: sample.test_object_nd || '',
  test_purpose: sample.test_purpose ?? undefined,
});

export type UseEditSampleModalParams = {
  open: boolean;
  onClose: () => void;
  onSuccess: () => void;
  sample: Sample;
  laboratoryId?: number;
  departmentId?: number;
};

/** Оркестрация модалки редактирования пробы. */
export const useEditSampleModal = ({
  open,
  onClose,
  onSuccess,
  sample,
  laboratoryId,
  departmentId,
}: UseEditSampleModalParams) => {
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

  const updateSampleMutation = useUpdateSample();
  const [formData, setFormData] = useState<SampleFormValues>(() => toFormValues(sample));
  const [errors, setErrors] = useState<Partial<Record<keyof SampleFormValues, boolean>>>({});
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
  const testObjectSelectOptions = useMemo(() => {
    const liveItems = testObjectsPlaceholder ? [] : (testObjectOptionsData ?? []);
    const options = liveItems.map(item => ({
      value: item.id,
      label: item.name,
    }));
    if (sample.test_object_id && !options.some(option => option.value === sample.test_object_id)) {
      options.push({
        value: sample.test_object_id,
        label: formatTestObjectCatalogLabel(sample.test_object, true),
      });
    }
    return options;
  }, [testObjectOptionsData, testObjectsPlaceholder, sample.test_object_id, sample.test_object]);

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

  const { data: addedByEmployeeData } = useEmployeeByHsnils(
    sample.added_by,
    false,
    open && !!sample.added_by
  );
  const addedByEmployee = sample.added_by && addedByEmployeeData ? addedByEmployeeData : null;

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

  useEffect(() => {
    if (open && sample) {
      setFormData(toFormValues(sample));
      setErrors({});
      if (sample.selection_conditions && typeof sample.selection_conditions === 'object') {
        setSelectionConditions(sample.selection_conditions as Record<string, string>);
      } else {
        setSelectionConditions({});
      }
    }
  }, [open, sample]);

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
    const newErrors: Partial<Record<keyof SampleFormValues, boolean>> = {};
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

    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors);
      notify.error(REQUIRED_FIELDS_MESSAGE);
      return false;
    }

    setErrors({});
    return true;
  };

  const handleSubmit = async () => {
    if (!validateForm()) {
      return;
    }

    const processedSelectionConditions: Record<string, string> = {};
    Object.keys(selectionConditions).forEach(key => {
      const value = selectionConditions[key];
      if (value && value.trim() !== '') {
        processedSelectionConditions[key] = value.replace(',', '.');
      }
    });

    // null — явная очистка nullable-поля в PATCH; undefined — поле не трогаем
    const sampleData: SampleUpdate = {
      registration_number: formData.registration_number,
      sample_type: formData.sample_type ?? null,
      test_purpose: formData.test_purpose ?? null,
      test_object_id: formData.test_object_id,
      sampling_date: formData.sampling_date
        ? dayjs(formData.sampling_date).format('YYYY-MM-DD')
        : null,
      receiving_date: formData.receiving_date
        ? dayjs(formData.receiving_date).format('YYYY-MM-DD')
        : null,
      branch_id: formData.branch_id ?? null,
      sampling_location_id: formData.sampling_location_id ?? null,
      well: optionalText(formData.well) ?? null,
      mode: formData.mode ?? null,
      indicators_count: canShow('indicators_count')
        ? (formData.indicators_count ?? null)
        : undefined,
      test_object_nd: optionalText(formData.test_object_nd) ?? null,
      selection_conditions:
        Object.keys(processedSelectionConditions).length > 0
          ? processedSelectionConditions
          : selectionConditionsFields.length > 0
            ? null
            : undefined,
    };

    try {
      await updateSampleMutation.mutateAsync({ id: sample.id, data: sampleData });
      onSuccess();
    } catch (error: unknown) {
      notify.error(extractErrorMessage(error, 'Не удалось обновить пробу'));
    }
  };

  const handleCancel = () => {
    setFormData(toFormValues(sample));
    setSelectionConditions({});
    setErrors({});
    onClose();
  };

  const handleSelectionConditionChange = (field: string, value: string) => {
    setSelectionConditions(prev => ({
      ...prev,
      [field]: value === '' ? '' : value,
    }));
  };

  return {
    formData,
    errors,
    canShow,
    terminologyLabel,
    sampleTypeOptions,
    testPurposeOptions,
    testObjectSelectOptions,
    testObjectDisabled: canShowBranch && !formData.branch_id,
    branchOptions,
    branchesLoading,
    samplingLocationOptions,
    locationsLoading,
    wellModeOptions,
    wellModesLoading,
    addedByEmployee,
    selectionConditionsFields,
    selectionConditions,
    handleSelectionConditionChange,
    handleFieldChange,
    handleSubmit,
    handleCancel,
  };
};

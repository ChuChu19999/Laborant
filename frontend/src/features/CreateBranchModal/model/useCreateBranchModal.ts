import { useEffect, useMemo, useState } from 'react';
import { useCreateBranch, type BranchFormValues } from '@/entities/Branch';
import { useTestObjectsForSelect } from '@/entities/TestObject';
import { extractAxiosFieldError, extractErrorMessage } from '@/shared/lib/errors';
import { notify } from '@/shared/lib/notify';

const EMPTY_FORM: BranchFormValues = {
  name: '',
  phone: '',
  note: '',
  customer_activity_place: '',
  test_object_ids: [],
};
const NAME_REQUIRED = 'Название филиала обязательно';

export type UseCreateBranchModalParams = {
  open: boolean;
  laboratoryId: number;
  departmentId?: number;
  showPhone: boolean;
  showNote: boolean;
  showCustomerActivityPlace: boolean;
  onClose: () => void;
  onSuccess?: () => void;
};

/** Оркестрация модалки создания филиала. */
export const useCreateBranchModal = ({
  open,
  laboratoryId,
  departmentId,
  showPhone,
  showNote,
  showCustomerActivityPlace,
  onClose,
  onSuccess,
}: UseCreateBranchModalParams) => {
  const createBranchMutation = useCreateBranch();
  const { data: testObjects = [], isLoading: testObjectsLoading } = useTestObjectsForSelect(
    laboratoryId,
    departmentId,
    open
  );
  const [formData, setFormData] = useState<BranchFormValues>(EMPTY_FORM);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(false);

  const testObjectOptions = useMemo(
    () => testObjects.map(item => ({ value: item.id, label: item.name })),
    [testObjects]
  );

  useEffect(() => {
    if (open) {
      setFormData(EMPTY_FORM);
      setErrors({});
    }
  }, [open]);

  const handleFieldChange = (field: keyof BranchFormValues, value: string | number[]) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    if (errors[field]) {
      setErrors(prev => ({ ...prev, [field]: '' }));
    }
  };

  const validate = (): boolean => {
    const newErrors: Record<string, string> = {};
    if (!formData.name.trim()) {
      newErrors.name = NAME_REQUIRED;
    }
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSave = async () => {
    if (!validate()) {
      return;
    }

    try {
      setLoading(true);
      await createBranchMutation.mutateAsync({
        name: formData.name.trim(),
        phone: showPhone ? formData.phone.trim() || undefined : undefined,
        note: showNote ? formData.note.trim() || undefined : undefined,
        customer_activity_place: showCustomerActivityPlace
          ? formData.customer_activity_place.trim() || undefined
          : undefined,
        laboratory_id: laboratoryId,
        department_id: departmentId,
        test_object_ids: formData.test_object_ids,
      });
      setFormData(EMPTY_FORM);
      setErrors({});
      onSuccess?.();
      onClose();
    } catch (error: unknown) {
      const nameError = extractAxiosFieldError(error, 'name');
      if (nameError) {
        setErrors({ name: nameError });
        return;
      }
      notify.error(extractErrorMessage(error, 'Не удалось добавить филиал'));
    } finally {
      setLoading(false);
    }
  };

  const handleClose = () => {
    if (loading) {
      return;
    }
    setFormData(EMPTY_FORM);
    setErrors({});
    onClose();
  };

  return {
    formData,
    errors,
    handleFieldChange,
    handleSave,
    handleClose,
    testObjectOptions,
    testObjectsLoading,
  };
};

import { useEffect, useState } from 'react';
import { useUpdateBranch, type Branch, type BranchFormValues } from '@/entities/Branch';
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

export type UseEditBranchModalParams = {
  open: boolean;
  branch: Branch | null;
  showPhone: boolean;
  showNote: boolean;
  showCustomerActivityPlace: boolean;
  onClose: () => void;
  onSuccess?: () => void;
};

/** Оркестрация модалки редактирования филиала. */
export const useEditBranchModal = ({
  open,
  branch,
  showPhone,
  showNote,
  showCustomerActivityPlace,
  onClose,
  onSuccess,
}: UseEditBranchModalParams) => {
  const updateBranchMutation = useUpdateBranch();
  const [formData, setFormData] = useState<BranchFormValues>(EMPTY_FORM);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (branch && open) {
      setFormData({
        name: branch.name || '',
        phone: branch.phone || '',
        note: branch.note || '',
        customer_activity_place: branch.customer_activity_place || '',
        test_object_ids: [],
      });
      setErrors({});
    }
  }, [branch, open]);

  const handleFieldChange = (field: keyof BranchFormValues, value: string | number[]) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    if (typeof value === 'string' && errors[field]) {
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
    if (!branch?.id || !validate()) {
      return;
    }

    try {
      setLoading(true);
      const updateData: {
        name?: string;
        phone?: string | null;
        note?: string | null;
        customer_activity_place?: string | null;
      } = {};
      if (formData.name.trim() !== branch.name) {
        updateData.name = formData.name.trim();
      }
      if (showPhone && formData.phone.trim() !== (branch.phone || '')) {
        updateData.phone = formData.phone.trim() || null;
      }
      if (showNote && formData.note.trim() !== (branch.note || '')) {
        updateData.note = formData.note.trim() || null;
      }
      if (
        showCustomerActivityPlace &&
        formData.customer_activity_place.trim() !== (branch.customer_activity_place || '')
      ) {
        updateData.customer_activity_place = formData.customer_activity_place.trim() || null;
      }

      if (Object.keys(updateData).length > 0) {
        await updateBranchMutation.mutateAsync({ id: branch.id, data: updateData });
      }

      onSuccess?.();
      onClose();
    } catch (error: unknown) {
      const nameError = extractAxiosFieldError(error, 'name');
      if (nameError) {
        setErrors({ name: nameError });
        return;
      }
      notify.error(extractErrorMessage(error, 'Не удалось обновить филиал'));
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
  };
};

import { useEffect, useMemo, useState } from 'react';
import {
  useUpdateNdNorm,
  type NdNorm,
  type NdNormFormValues,
  type NdNormUpdate,
} from '@/entities/NdNorm';
import { formatTestObjectCatalogLabel, useTestObjectsForSelect } from '@/entities/TestObject';
import { notify } from '@/shared/lib/notify';
import type { ResearchMethodDisplayItem } from '@/entities/ResearchMethod';

export type UseEditNdNormModalParams = {
  open: boolean;
  onClose: () => void;
  onSuccess: () => void;
  ndNorm: NdNorm;
  methods: ResearchMethodDisplayItem[];
};

/** Оркестрация модалки редактирования нормы НД. */
export const useEditNdNormModal = ({
  open,
  onClose,
  onSuccess,
  ndNorm,
  methods,
}: UseEditNdNormModalParams) => {
  const updateNdNormMutation = useUpdateNdNorm();
  const [errors, setErrors] = useState<Partial<Record<'name' | 'test_object_id', boolean>>>({});
  const [formData, setFormData] = useState<NdNormFormValues>({
    name: '',
    test_object_id: undefined,
    methodTexts: {},
  });

  const { data: testObjectItems = [] } = useTestObjectsForSelect(
    ndNorm.laboratory_id,
    ndNorm.department_id,
    open
  );
  const testObjectOptions = useMemo(() => {
    const options = testObjectItems.map(item => ({
      value: item.id,
      label: item.name,
    }));
    if (ndNorm.test_object_id && !options.some(option => option.value === ndNorm.test_object_id)) {
      options.push({
        value: ndNorm.test_object_id,
        label: formatTestObjectCatalogLabel(ndNorm.test_object, true),
      });
    }
    return options;
  }, [testObjectItems, ndNorm.test_object_id, ndNorm.test_object]);

  useEffect(() => {
    if (open && ndNorm) {
      const texts: Record<number, string> = {};
      ndNorm.method_data?.forEach(item => {
        texts[item.method_id] = item.value || '';
      });
      setFormData({
        name: ndNorm.name,
        test_object_id: ndNorm.test_object_id,
        methodTexts: texts,
      });
      setErrors({});
    }
  }, [open, ndNorm]);

  const handleChange = (patch: Partial<NdNormFormValues>) => {
    setFormData(prev => ({ ...prev, ...patch }));
    setErrors(prev => {
      const next = { ...prev };
      if (patch.name !== undefined) {
        next.name = false;
      }
      if (patch.test_object_id !== undefined) {
        next.test_object_id = false;
      }
      return next;
    });
  };

  const validateForm = (): boolean => {
    const newErrors: Partial<Record<'name' | 'test_object_id', boolean>> = {};

    if (!formData.name.trim()) {
      newErrors.name = true;
    }
    if (!formData.test_object_id) {
      newErrors.test_object_id = true;
    }

    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors);
      if (newErrors.name) {
        notify.error('Пожалуйста, заполните наименование нормы');
      } else if (newErrors.test_object_id) {
        notify.error('Пожалуйста, выберите объект испытаний');
      }
      return false;
    }

    setErrors({});
    return true;
  };

  const handleSave = async () => {
    if (!validateForm()) {
      return;
    }

    const updateData: NdNormUpdate = {
      name: formData.name.trim(),
      test_object_id: formData.test_object_id,
      method_data: methods.map(method => ({
        method_id: method.id,
        value: (formData.methodTexts[method.id] || '').trim(),
      })),
    };

    await updateNdNormMutation.mutateAsync({ id: ndNorm.id, data: updateData });
    onSuccess();
  };

  const handleCancel = () => {
    onClose();
  };

  return {
    formData,
    errors,
    testObjectOptions,
    handleChange,
    handleSave,
    handleCancel,
  };
};

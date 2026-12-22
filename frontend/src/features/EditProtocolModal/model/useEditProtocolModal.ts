import { useEffect, useMemo, useState } from 'react';
import dayjs from 'dayjs';
import 'dayjs/locale/ru';
import { useEmployeeByHsnils } from '@/entities/Employee';
import { useLaboratory } from '@/entities/Laboratory';
import {
  useAvailableProtocolTemplates,
  useUpdateProtocol,
  type Protocol,
  type ProtocolFormValues,
  type ProtocolTemplate,
  type ProtocolUpdate,
  isValidRailwayTankCars,
  RAILWAY_TANK_CARS_FORMAT_MESSAGE,
} from '@/entities/Protocol';
import {
  PROTOCOL_OPTIONAL_FIELDS,
  resolvePermissionsForScope,
  usePermissionsContext,
} from '@/entities/Role';
import { useSamplesForProtocol } from '@/entities/Sample';
import { extractErrorMessage } from '@/shared/lib/errors';
import { notify } from '@/shared/lib/notify';

dayjs.locale('ru');

const EMPTY_FORM: ProtocolFormValues = {
  test_protocol_number: '',
  test_protocol_date: null,
  is_accredited: false,
  sampling_act_number: '',
  sampling_act_date: null,
  sampling_request_number: '',
  sampling_request_date: null,
  sampling_method_nd: '',
  sampling_plan_number: '',
  railway_tank_cars: '',
  issued: null,
  approved: null,
  issued_position: undefined,
  approved_position: undefined,
  protocol_template_id: undefined,
  samples: [],
};

const REQUIRED_FIELDS_MESSAGE = 'Пожалуйста, заполните все обязательные поля';

const optionalText = (value: string) => {
  const trimmed = value.trim();
  return trimmed !== '' ? trimmed : undefined;
};

const toFormValues = (protocol: Protocol): ProtocolFormValues => ({
  test_protocol_number: protocol.test_protocol_number || '',
  test_protocol_date: protocol.test_protocol_date ? dayjs(protocol.test_protocol_date) : null,
  is_accredited: protocol.is_accredited || false,
  sampling_act_number: protocol.sampling_act_number || '',
  sampling_act_date: protocol.sampling_act_date ? dayjs(protocol.sampling_act_date) : null,
  sampling_request_number: protocol.sampling_request_number || '',
  sampling_request_date: protocol.sampling_request_date
    ? dayjs(protocol.sampling_request_date)
    : null,
  sampling_method_nd: protocol.sampling_method_nd || '',
  sampling_plan_number: protocol.sampling_plan_number || '',
  railway_tank_cars: protocol.railway_tank_cars || '',
  issued: null,
  approved: null,
  issued_position: protocol.issued_position || undefined,
  approved_position: protocol.approved_position || undefined,
  protocol_template_id: protocol.protocol_template_id || undefined,
  samples: protocol.samples || [],
});

export type UseEditProtocolModalParams = {
  open: boolean;
  onClose: () => void;
  onSuccess: () => void;
  protocol: Protocol;
  laboratoryId?: number;
  departmentId?: number;
};

/** Оркестрация модалки редактирования протокола. */
export const useEditProtocolModal = ({
  open,
  onClose,
  onSuccess,
  protocol,
  laboratoryId,
  departmentId,
}: UseEditProtocolModalParams) => {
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
      return new Set<string>(PROTOCOL_OPTIONAL_FIELDS);
    }
    return new Set(scopedPermissions?.protocols.visible_fields || []);
  }, [isFullAccess, scopedPermissions]);

  const canShow = (field: string) => visibleFields.has(field);

  const updateProtocolMutation = useUpdateProtocol();
  const [errors, setErrors] = useState<Partial<Record<keyof ProtocolFormValues, boolean>>>({});
  const [formData, setFormData] = useState<ProtocolFormValues>(EMPTY_FORM);

  const { data: issuedEmployee } = useEmployeeByHsnils(
    protocol.issued,
    true,
    open && !!protocol.issued
  );
  const { data: approvedEmployee } = useEmployeeByHsnils(
    protocol.approved,
    true,
    open && !!protocol.approved
  );

  const { data: templates = [], isLoading: templatesLoading } = useAvailableProtocolTemplates(
    laboratoryId,
    departmentId,
    !!laboratoryId,
    true
  );
  const { data: samplesData, isLoading: samplesLoading } = useSamplesForProtocol(
    laboratoryId,
    departmentId,
    !!laboratoryId
  );
  const { data: laboratory } = useLaboratory(laboratoryId, !!laboratoryId);
  const samples = samplesData?.items ?? [];
  const laboratoryName = laboratory?.full_name || '';

  const templateOptions = useMemo(() => {
    const grouped: Record<string, ProtocolTemplate[]> = {};
    const currentIds = new Set<number>();

    templates.forEach(template => {
      const list = grouped[template.name] ?? (grouped[template.name] = []);
      list.push(template);
    });

    Object.keys(grouped).forEach(name => {
      const groupTemplates = grouped[name];
      if (!groupTemplates) {
        return;
      }
      const activeTemplates = groupTemplates.filter(item => !item.deleted_at);
      if (activeTemplates[0]) {
        currentIds.add(activeTemplates[0].id);
      }
    });

    return templates.map(template => ({
      id: template.id,
      name: template.name,
      version: template.version,
      deleted_at: template.deleted_at,
      isCurrent: currentIds.has(template.id),
    }));
  }, [templates]);

  useEffect(() => {
    if (open && protocol) {
      setFormData(toFormValues(protocol));
      setErrors({});
    }
  }, [open, protocol]);

  useEffect(() => {
    if (!open || !issuedEmployee) {
      return;
    }
    setFormData(prev => ({
      ...prev,
      issued: {
        hsnils: issuedEmployee.hsnils,
        fullName: issuedEmployee.fullName,
        employeePhoto: issuedEmployee.employeePhoto,
        jobTitle: issuedEmployee.jobTitle,
      },
    }));
  }, [open, issuedEmployee]);

  useEffect(() => {
    if (!open || !approvedEmployee) {
      return;
    }
    setFormData(prev => ({
      ...prev,
      approved: {
        hsnils: approvedEmployee.hsnils,
        fullName: approvedEmployee.fullName,
        employeePhoto: approvedEmployee.employeePhoto,
        jobTitle: approvedEmployee.jobTitle,
      },
    }));
  }, [open, approvedEmployee]);

  const handleFieldChange = <K extends keyof ProtocolFormValues>(
    field: K,
    value: ProtocolFormValues[K]
  ) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    if (errors[field]) {
      setErrors(prev => ({ ...prev, [field]: false }));
    }
  };

  const validateForm = (): boolean => {
    const newErrors: Partial<Record<keyof ProtocolFormValues, boolean>> = {};
    if (!formData.sampling_act_number.trim()) {
      newErrors.sampling_act_number = true;
    }
    if (canShow('railway_tank_cars') && !isValidRailwayTankCars(formData.railway_tank_cars)) {
      newErrors.railway_tank_cars = true;
    }

    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors);
      notify.error(
        newErrors.sampling_act_number ? REQUIRED_FIELDS_MESSAGE : RAILWAY_TANK_CARS_FORMAT_MESSAGE
      );
      return false;
    }

    setErrors({});
    return true;
  };

  const handleSave = async () => {
    if (!validateForm()) {
      return;
    }

    // null — явная очистка nullable-поля в PATCH; samples всегда шлём, в т.ч. [] для снятия привязок
    const protocolData: ProtocolUpdate = {
      test_protocol_number: optionalText(formData.test_protocol_number) ?? null,
      test_protocol_date: formData.test_protocol_date
        ? formData.test_protocol_date.format('YYYY-MM-DD')
        : null,
      is_accredited: formData.is_accredited,
      sampling_act_number: formData.sampling_act_number,
      sampling_act_date: formData.sampling_act_date
        ? formData.sampling_act_date.format('YYYY-MM-DD')
        : null,
      sampling_request_number: optionalText(formData.sampling_request_number) ?? null,
      sampling_request_date: formData.sampling_request_date
        ? formData.sampling_request_date.format('YYYY-MM-DD')
        : null,
      sampling_method_nd: optionalText(formData.sampling_method_nd) ?? null,
      sampling_plan_number: optionalText(formData.sampling_plan_number) ?? null,
      railway_tank_cars: optionalText(formData.railway_tank_cars) ?? null,
      issued: formData.issued?.hsnils ?? null,
      approved: formData.approved?.hsnils ?? null,
      issued_position: formData.issued_position ?? null,
      approved_position: formData.approved_position ?? null,
      protocol_template_id: formData.protocol_template_id ?? null,
      samples: formData.samples,
    };

    try {
      await updateProtocolMutation.mutateAsync({ id: protocol.id, data: protocolData });
      onSuccess();
    } catch (error: unknown) {
      notify.error(extractErrorMessage(error, 'Не удалось обновить протокол'));
    }
  };

  const handleCancel = () => {
    setFormData(toFormValues(protocol));
    setErrors({});
    onClose();
  };

  return {
    formData,
    errors,
    canShow,
    laboratoryName,
    templateOptions,
    templatesLoading,
    samples,
    samplesLoading,
    handleFieldChange,
    handleSave,
    handleCancel,
  };
};

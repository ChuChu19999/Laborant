import { FormField } from '@/shared/ui/FormField';
import { Input, Select } from '@/shared/ui/FormItems';
import './BranchFormFields.css';
import type { ChangeEvent } from 'react';

export interface BranchFormValues {
  name: string;
  phone: string;
  note: string;
  customer_activity_place: string;
  test_object_ids: number[];
}

export interface BranchTestObjectOption {
  value: number;
  label: string;
}

interface BranchFormFieldsProps {
  value: BranchFormValues;
  onChange: (field: keyof BranchFormValues, value: string | number[]) => void;
  errors?: Partial<Record<keyof BranchFormValues | 'general', string>>;
  showPhone: boolean;
  showNote: boolean;
  showCustomerActivityPlace: boolean;
  showTestObjects?: boolean;
  testObjectOptions?: BranchTestObjectOption[];
  testObjectsLoading?: boolean;
}

const BranchFormFields = ({
  value,
  onChange,
  errors = {},
  showPhone,
  showNote,
  showCustomerActivityPlace,
  showTestObjects = false,
  testObjectOptions = [],
  testObjectsLoading = false,
}: BranchFormFieldsProps) => {
  const handleChange =
    (field: 'name' | 'phone' | 'note' | 'customer_activity_place') =>
    (event: ChangeEvent<HTMLInputElement>) => {
      onChange(field, event.target.value);
    };

  return (
    <div className="branch-form">
      {errors.general ? <div className="branch-form-error">{errors.general}</div> : null}
      <FormField
        label={
          <>
            Название филиала <span className="branch-form-required">*</span>
          </>
        }
        labelClassName="branch-form-label"
        itemClassName="branch-form-item"
        error={errors.name ? <div className="branch-form-error">{errors.name}</div> : undefined}
      >
        {fieldId => (
          <Input
            id={fieldId}
            value={value.name}
            onChange={handleChange('name')}
            placeholder="Введите название филиала"
            status={errors.name ? 'error' : ''}
            required
          />
        )}
      </FormField>
      {showPhone ? (
        <FormField
          label="Номер телефона"
          labelClassName="branch-form-label"
          itemClassName="branch-form-item"
        >
          {fieldId => (
            <Input
              id={fieldId}
              value={value.phone}
              onChange={handleChange('phone')}
              placeholder="Введите номер телефона (необязательно)"
            />
          )}
        </FormField>
      ) : null}
      {showNote ? (
        <FormField
          label="Примечание"
          labelClassName="branch-form-label"
          itemClassName="branch-form-item"
        >
          {fieldId => (
            <Input
              id={fieldId}
              value={value.note}
              onChange={handleChange('note')}
              placeholder="Введите примечание (необязательно)"
              maxLength={255}
            />
          )}
        </FormField>
      ) : null}
      {showCustomerActivityPlace ? (
        <FormField
          label="Место осуществления деятельности заказчика"
          labelClassName="branch-form-label"
          itemClassName="branch-form-item"
        >
          {fieldId => (
            <Input
              id={fieldId}
              value={value.customer_activity_place}
              onChange={handleChange('customer_activity_place')}
              placeholder="Введите место осуществления деятельности заказчика (необязательно)"
            />
          )}
        </FormField>
      ) : null}
      {showTestObjects ? (
        <FormField
          label="Объекты испытаний"
          labelClassName="branch-form-label"
          itemClassName="branch-form-item"
          tooltip="Выберите объекты испытаний, доступные при выборе этого филиала в пробе. Если ничего не выбрать, в пробе список объектов для филиала будет пустым."
        >
          {fieldId => (
            <Select
              id={fieldId}
              mode="multiple"
              allowClear
              showSearch
              optionFilterProp="label"
              loading={testObjectsLoading}
              placeholder="Выберите объекты испытаний"
              value={value.test_object_ids}
              options={testObjectOptions}
              onChange={next => onChange('test_object_ids', next as number[])}
              style={{ width: '100%' }}
            />
          )}
        </FormField>
      ) : null}
    </div>
  );
};

export default BranchFormFields;

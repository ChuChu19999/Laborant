import { FormField } from '@/shared/ui/FormField';
import { Input } from '@/shared/ui/FormItems';
import './BranchFormFields.css';
import type { ChangeEvent } from 'react';

export interface BranchFormValues {
  name: string;
  phone: string;
  customer_activity_place: string;
}

interface BranchFormFieldsProps {
  value: BranchFormValues;
  onChange: (field: keyof BranchFormValues, value: string) => void;
  errors?: Partial<Record<keyof BranchFormValues | 'general', string>>;
  showPhone: boolean;
  showCustomerActivityPlace: boolean;
}

const BranchFormFields = ({
  value,
  onChange,
  errors = {},
  showPhone,
  showCustomerActivityPlace,
}: BranchFormFieldsProps) => {
  const handleChange =
    (field: keyof BranchFormValues) => (event: ChangeEvent<HTMLInputElement>) => {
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
    </div>
  );
};

export default BranchFormFields;

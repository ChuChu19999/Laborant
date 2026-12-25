import { VisibilityScopeForm } from '@/entities/Laboratory/@x/TestObject';
import { DictionarySourceHint, type VisibilityScope } from '@/entities/Role/@x/TestObject';
import { FormField } from '@/shared/ui/FormField';
import { Input } from '@/shared/ui/FormItems';
import {
  TEST_OBJECT_ABBREVIATION_HINT,
  TEST_OBJECT_CREATE_HINT,
  TEST_OBJECT_IDENTITY_LOCKED_HINT,
  TEST_OBJECT_VISIBILITY_HINT,
} from '../../lib/testObjectHints';
import type { ChangeEvent } from 'react';
import './TestObjectFormFields.css';

export interface TestObjectFormValues {
  name: string;
  tag: string;
  protocol_abbreviation: string;
  visibility_scope: VisibilityScope;
}

interface TestObjectFormFieldsProps {
  value: TestObjectFormValues;
  onChange: (patch: Partial<TestObjectFormValues>) => void;
  errors?: Partial<Record<'name' | 'tag', boolean>>;
  identityLocked?: boolean;
  ilninmNameWarning?: string | null;
}

const TestObjectFormFields = ({
  value,
  onChange,
  errors = {},
  identityLocked = false,
  ilninmNameWarning = null,
}: TestObjectFormFieldsProps) => {
  const handleInputChange =
    (field: 'name' | 'tag' | 'protocol_abbreviation') => (event: ChangeEvent<HTMLInputElement>) => {
      onChange({ [field]: event.target.value });
    };

  const identityHint = identityLocked ? TEST_OBJECT_IDENTITY_LOCKED_HINT : TEST_OBJECT_CREATE_HINT;

  return (
    <div className="test-object-form">
      <FormField
        label={
          <>
            Наименование <span className="test-object-form-required">*</span>
          </>
        }
        itemClassName="test-object-form-group"
        tooltip={identityHint}
      >
        {fieldId => (
          <Input
            id={fieldId}
            value={value.name}
            onChange={handleInputChange('name')}
            placeholder="Введите наименование"
            status={errors.name ? 'error' : ''}
            disabled={identityLocked}
          />
        )}
      </FormField>
      {ilninmNameWarning ? <p className="test-object-form-warning">{ilninmNameWarning}</p> : null}

      <FormField
        label={
          <>
            Тег <span className="test-object-form-required">*</span>
          </>
        }
        itemClassName="test-object-form-group"
        tooltip={identityHint}
      >
        {fieldId => (
          <Input
            id={fieldId}
            value={value.tag}
            onChange={handleInputChange('tag')}
            placeholder="Например: oil, condensate, oil_calibration"
            status={errors.tag ? 'error' : ''}
            disabled={identityLocked}
          />
        )}
      </FormField>

      <FormField
        label="Аббревиатура для протокола"
        itemClassName="test-object-form-group"
        tooltip={TEST_OBJECT_ABBREVIATION_HINT}
      >
        {fieldId => (
          <Input
            id={fieldId}
            value={value.protocol_abbreviation}
            onChange={handleInputChange('protocol_abbreviation')}
            placeholder="Например: н, дк, НГКС"
            maxLength={8}
          />
        )}
      </FormField>

      <FormField
        label="Область видимости"
        itemClassName="test-object-form-group"
        labelMode="group"
        tooltip={
          <>
            <DictionarySourceHint source="laboratory_management" />
            <p>{TEST_OBJECT_VISIBILITY_HINT}</p>
          </>
        }
      >
        {(_fieldId, labelId) => (
          <div aria-labelledby={labelId}>
            <VisibilityScopeForm
              value={value.visibility_scope}
              onChange={(visibility_scope: VisibilityScope) => onChange({ visibility_scope })}
            />
          </div>
        )}
      </FormField>
    </div>
  );
};

export default TestObjectFormFields;

import { useState } from 'react';
import { Collapse } from 'antd';
import { ResearchMethodFormFields } from '@/entities/ResearchMethod';
import { ConvergenceConditionsSection } from './sections/ConvergenceConditionsSection';
import { InputDataFieldsSection } from './sections/InputDataFieldsSection';
import { IntermediateFieldsSection } from './sections/IntermediateFieldsSection';
import { MainFormulaSection } from './sections/MainFormulaSection';
import { MeasurementErrorSection } from './sections/MeasurementErrorSection';
import { RoundingSection } from './sections/RoundingSection';
import type { IntermediateFieldForm, ResearchMethodFormData } from '../lib';
import type { FormulaFieldEditor } from '../model/useFormulaFieldEditor';
import type { ChangeEvent, Dispatch, SetStateAction } from 'react';

type SampleTypeOption = { value: string; label: string };

const METHOD_FORM_SECTION_KEYS = [
  'identity',
  'input',
  'intermediate',
  'formula',
  'convergence',
  'result',
] as const;

type MethodFormSectionKey = (typeof METHOD_FORM_SECTION_KEYS)[number];

type ResearchMethodSingleFormProps = {
  formData: ResearchMethodFormData;
  setFormData: Dispatch<SetStateAction<ResearchMethodFormData>>;
  sampleTypeOptions: SampleTypeOption[];
  sampleTypesLoading: boolean;
  laboratoryId?: number;
  departmentId?: number;
  formulaEditor: FormulaFieldEditor;
  onSampleTypeChange: (checkedValues: string[]) => void;
  onInputChange: (e: ChangeEvent<HTMLInputElement>) => void;
  onInputDataChange: (index: number, field: string, value: unknown) => void;
  onDeleteInputField: (index: number) => void;
  onAddInputField: () => void;
  onIntermediateDataChange: (index: number, field: string, value: unknown) => void;
  onDeleteIntermediateField: (index: number) => void;
  onAddIntermediateField: () => void;
  onRangeChange: (fieldIndex: number, rangeIndex: number, key: string, value: string) => void;
  onAddRange: (fieldIndex: number) => void;
  onDeleteRange: (fieldIndex: number, rangeIndex: number) => void;
  getRoundingMode: (field: IntermediateFieldForm) => 'result' | 'custom' | 'multiple';
  onRoundingModeChange: (index: number, mode: 'result' | 'custom' | 'multiple') => void;
  onConvergenceChange: (index: number, field: string, value: unknown) => void;
  onAddConvergenceCondition: () => void;
  onDeleteConvergenceCondition: (index: number) => void;
  onMeasurementErrorTypeChange: (type: 'fixed' | 'formula' | 'range' | 'none') => void;
  onMeasurementErrorValueChange: (value: string | ChangeEvent<HTMLInputElement>) => void;
};

function toKeyList(keys: string | string[]): string[] {
  return Array.isArray(keys) ? keys : [keys];
}

function sectionLabel(title: string, count?: number): string {
  return count == null ? title : `${title} (${count})`;
}

export const ResearchMethodSingleForm = ({
  formData,
  setFormData,
  sampleTypeOptions,
  sampleTypesLoading,
  laboratoryId,
  departmentId,
  formulaEditor,
  onSampleTypeChange,
  onInputChange,
  onInputDataChange,
  onDeleteInputField,
  onAddInputField,
  onIntermediateDataChange,
  onDeleteIntermediateField,
  onAddIntermediateField,
  onRangeChange,
  onAddRange,
  onDeleteRange,
  getRoundingMode,
  onRoundingModeChange,
  onConvergenceChange,
  onAddConvergenceCondition,
  onDeleteConvergenceCondition,
  onMeasurementErrorTypeChange,
  onMeasurementErrorValueChange,
}: ResearchMethodSingleFormProps) => {
  const [openSections, setOpenSections] = useState<string[]>([]);
  const [collapseAllCards, setCollapseAllCards] = useState(0);

  const handleSectionsChange = (keys: string | string[]) => {
    setOpenSections(toKeyList(keys));
  };

  const collapseSections = () => {
    setOpenSections([]);
    setCollapseAllCards(value => value + 1);
  };

  return (
    <>
      <div className="method-form-collapse-toolbar">
        <button
          type="button"
          className="method-form-collapse-toolbar-btn"
          onClick={collapseSections}
        >
          Свернуть всё
        </button>
        <button
          type="button"
          className="method-form-collapse-toolbar-btn"
          onClick={() => setOpenSections([...METHOD_FORM_SECTION_KEYS])}
        >
          Развернуть всё
        </button>
      </div>

      <Collapse
        className="method-form-sections"
        activeKey={openSections}
        onChange={handleSectionsChange}
        items={[
          {
            key: 'identity' satisfies MethodFormSectionKey,
            label: 'Основные сведения',
            children: (
              <ResearchMethodFormFields
                sections={['name', 'catalog', 'sample_type']}
                value={formData}
                onChange={patch => {
                  if (patch.sample_type !== undefined) {
                    onSampleTypeChange(patch.sample_type);
                  }
                  const rest = { ...patch };
                  delete rest.sample_type;
                  if (Object.keys(rest).length > 0) {
                    setFormData(prev => ({ ...prev, ...rest }));
                  }
                }}
                sampleTypeOptions={sampleTypeOptions}
                sampleTypesLoading={sampleTypesLoading}
                laboratoryId={laboratoryId}
                departmentId={departmentId}
              />
            ),
          },
          {
            key: 'input' satisfies MethodFormSectionKey,
            label: sectionLabel('Поля ввода данных', formData.input_data.fields.length),
            children: (
              <InputDataFieldsSection
                formData={formData}
                collapseAllSignal={collapseAllCards}
                onInputDataChange={onInputDataChange}
                onDeleteField={onDeleteInputField}
                onAddField={onAddInputField}
              />
            ),
          },
          {
            key: 'intermediate' satisfies MethodFormSectionKey,
            label: sectionLabel(
              'Промежуточные вычисления',
              formData.intermediate_data.fields.length
            ),
            children: (
              <IntermediateFieldsSection
                formData={formData}
                collapseAllSignal={collapseAllCards}
                formulaEditor={formulaEditor}
                onIntermediateDataChange={onIntermediateDataChange}
                onDeleteField={onDeleteIntermediateField}
                onAddField={onAddIntermediateField}
                onRangeChange={onRangeChange}
                onAddRange={onAddRange}
                onDeleteRange={onDeleteRange}
                getRoundingMode={getRoundingMode}
                onRoundingModeChange={onRoundingModeChange}
              />
            ),
          },
          {
            key: 'formula' satisfies MethodFormSectionKey,
            label: 'Формула расчёта результата',
            children: (
              <MainFormulaSection
                formula={formData.formula}
                onChange={onInputChange}
                formulaEditor={formulaEditor}
              />
            ),
          },
          {
            key: 'convergence' satisfies MethodFormSectionKey,
            label: sectionLabel(
              'Условия повторяемости',
              formData.convergence_conditions.formulas.length
            ),
            children: (
              <ConvergenceConditionsSection
                formData={formData}
                collapseAllSignal={collapseAllCards}
                formulaEditor={formulaEditor}
                onConvergenceChange={onConvergenceChange}
                onAddCondition={onAddConvergenceCondition}
                onDeleteCondition={onDeleteConvergenceCondition}
              />
            ),
          },
          {
            key: 'result' satisfies MethodFormSectionKey,
            label: 'Погрешность и округление результата',
            children: (
              <>
                <MeasurementErrorSection
                  formData={formData}
                  formulaEditor={formulaEditor}
                  onTypeChange={onMeasurementErrorTypeChange}
                  onValueChange={onMeasurementErrorValueChange}
                />
                <RoundingSection formData={formData} onInputChange={onInputChange} />
              </>
            ),
          },
        ]}
      />
    </>
  );
};

import { intermediateFieldCollapseLabel } from '../../lib/collapseLabels';
import { AddFieldButton } from '../AddFieldButton';
import { MethodFormCardsCollapse } from '../MethodFormCardsCollapse';
import { IntermediateFieldItem } from './IntermediateFieldItem';
import type { IntermediateFieldForm, ResearchMethodFormData } from '../../lib';
import type { FormulaFieldEditor } from '../../model/useFormulaFieldEditor';

type IntermediateFieldsSectionProps = {
  formData: ResearchMethodFormData;
  collapseAllSignal?: number;
  formulaEditor: FormulaFieldEditor;
  onIntermediateDataChange: (index: number, field: string, value: unknown) => void;
  onDeleteField: (index: number) => void;
  onAddField: () => void;
  onRangeChange: (fieldIndex: number, rangeIndex: number, key: string, value: string) => void;
  onAddRange: (fieldIndex: number) => void;
  onDeleteRange: (fieldIndex: number, rangeIndex: number) => void;
  getRoundingMode: (field: IntermediateFieldForm) => 'result' | 'custom' | 'multiple';
  onRoundingModeChange: (index: number, mode: 'result' | 'custom' | 'multiple') => void;
};

export const IntermediateFieldsSection = ({
  formData,
  collapseAllSignal,
  formulaEditor,
  onIntermediateDataChange,
  onDeleteField,
  onAddField,
  onRangeChange,
  onAddRange,
  onDeleteRange,
  getRoundingMode,
  onRoundingModeChange,
}: IntermediateFieldsSectionProps) => (
  <div className="form-section">
    <MethodFormCardsCollapse
      collapseAllSignal={collapseAllSignal}
      items={formData.intermediate_data.fields.map((field, index) => ({
        key: field.clientKey,
        label: intermediateFieldCollapseLabel(field.name, index, field.formula),
        deleteLabel: 'Удалить промежуточную переменную',
        onDelete: () => onDeleteField(index),
        children: (
          <IntermediateFieldItem
            field={field}
            index={index}
            formulaEditor={formulaEditor}
            onIntermediateDataChange={onIntermediateDataChange}
            onRangeChange={onRangeChange}
            onAddRange={onAddRange}
            onDeleteRange={onDeleteRange}
            getRoundingMode={getRoundingMode}
            onRoundingModeChange={onRoundingModeChange}
          />
        ),
      }))}
    />
    <div
      className={
        formData.intermediate_data.fields.length === 0 ? 'empty-fields-container' : undefined
      }
    >
      <AddFieldButton onClick={onAddField}>Добавить промежуточную переменную</AddFieldButton>
    </div>
  </div>
);

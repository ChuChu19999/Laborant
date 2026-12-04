import React from 'react';
import {
  CONVERGENCE_LABELS,
  formatConvergenceFormula,
  getConvergenceStepsDisplayParts,
  isMassFractionOilResearchMethod,
  isFractionalCondensateMethod,
  isFractionalOilMethod,
  isFractionalUmtsikMethod,
  roundValue,
  roundValueForCondensateFractional,
  roundValueForOilFractional,
  roundValueForUmtsikFractional,
} from '@/entities/ResearchMethod/@x/Calculation';
import { CircleHelpIcon } from '@/shared/ui/icons';
import { Tooltip } from '@/shared/ui/Tooltip';
import './CalculationResultCard.css';

interface ConditionInfo {
  satisfied: boolean;
  formula?: string;
  calculation_steps?: {
    type?: string;
    step?: {
      original?: string;
      evaluated?: string;
    };
    steps?: {
      original?: string;
      evaluated?: string;
      type?: string;
      condition?: {
        original?: string;
        evaluated?: string;
      };
      conditions?: {
        original?: string;
        evaluated?: string;
      }[];
    }[];
    step2?: string;
  };
  convergence_value?: string;
}

interface IntermediateField {
  name: string;
  description?: string;
  unit?: string;
}

interface IntermediateResultValue {
  value: string;
  reference: string;
}

interface CalculationResult {
  result?: string;
  result_reference?: string;
  result_display?: string;
  measurement_error?: string;
  unit?: string;
  convergence?: string;
  intermediate_results?: Record<string, string | IntermediateResultValue>;
  conditions_info?: ConditionInfo[];
  is_fractional_composition?: boolean;
}

interface CalculationResultCardProps {
  result: CalculationResult;
  currentMethod?: {
    name?: string;
    groups?: { name: string }[];
    intermediate_data?: {
      fields?: IntermediateField[];
    };
    input_data?: {
      fields?: {
        name: string;
        unit?: string;
      }[];
    };
  };
}

const CalculationResultCard = ({ result, currentMethod }: CalculationResultCardProps) => {
  const isMassFractionOilMethod = isMassFractionOilResearchMethod(currentMethod);
  const chlorideResultDisplay = result.result_display?.trim();
  const isFractionalComposition = result.is_fractional_composition;
  const csrValue = result.intermediate_results?.['Cср'];
  const csrValueStr =
    typeof csrValue === 'object' && 'value' in csrValue
      ? csrValue.value
      : typeof csrValue === 'string'
        ? csrValue
        : '';
  const shouldShowLessThan =
    isMassFractionOilMethod && csrValueStr && parseFloat(csrValueStr.replace(',', '.')) < 0.1;

  const formatFormula = (formula: string): string => formatConvergenceFormula(formula);

  const getResultText = (): React.ReactNode => {
    if (result.convergence === 'custom') {
      if (chlorideResultDisplay) {
        return ` ${chlorideResultDisplay}`;
      }
      return shouldShowLessThan ? ' менее 0,1' : ` ${result.result || ''}`;
    } else if (result.convergence === 'satisfactory') {
      if (shouldShowLessThan) {
        return ' менее 0,1';
      }
      // Специальная обработка для "выпадение парафина" - выводим без ± и единиц измерения
      if (result.result === 'выпадение парафина') {
        return <span>{result.result}</span>;
      }
      const resultValue = result.result || '';
      const unit = result.unit?.trim() || '';
      const measurementError = result.measurement_error?.trim() || '';

      if (!measurementError) {
        return (
          <span>
            {resultValue}
            {unit ? ` ${unit}` : ''}
          </span>
        );
      }

      return (
        <span>
          {resultValue} ± {measurementError}
          {unit ? ` ${unit}` : ''}
        </span>
      );
    } else if (result.convergence === 'absence') {
      return ' Отсутствие';
    } else if (result.convergence === 'traces') {
      return ' Следы';
    } else {
      return ' Неудовлетворительно';
    }
  };

  const getConvergenceLabel = (convergenceValue?: string): string => {
    if (!convergenceValue) return '';
    const label = CONVERGENCE_LABELS[convergenceValue as keyof typeof CONVERGENCE_LABELS];
    if (typeof label === 'function') {
      return label('');
    }
    return label || '';
  };

  const getIntermediateUnit = (name: string): string | undefined => {
    if (name === 'Объёмная доля потерь') {
      return '%';
    }

    const field = currentMethod?.intermediate_data?.fields?.find(f => f.name === name);
    if (field?.unit) {
      return field.unit;
    }

    const inputFields = currentMethod?.input_data?.fields || [];
    if (inputFields.length === 0) {
      return undefined;
    }

    const directMatch = inputFields.find(f => f.name === name && f.unit);
    if (directMatch?.unit) {
      return directMatch.unit;
    }

    const nameParts = name.split(' ');
    if (nameParts.length >= 2) {
      const tailName = nameParts.slice(-2).join(' ');
      const tailMatch = inputFields.find(f => f.name === tailName && f.unit);
      if (tailMatch?.unit) {
        return tailMatch.unit;
      }
    }

    return undefined;
  };

  const formatIntermediateValue = (
    name: string,
    value: string | IntermediateResultValue
  ): React.ReactNode => {
    if (typeof value === 'object' && 'value' in value && 'reference' in value) {
      const mainValueStr = String(value.value).replace('.', ',');
      const refValueStr = String(value.reference).replace('.', ',');

      if (isFractionalComposition && isFractionalOilMethod(currentMethod?.name)) {
        const mainFormatted = roundValueForOilFractional(String(value.value), name);
        const refFormatted = roundValueForOilFractional(String(value.reference), name);
        return (
          <>
            <span className="calculation-intermediate-main">
              {mainFormatted}{' '}
              <span className="calculation-intermediate-used-badge">(используется)</span>
            </span>
            <span className="calculation-intermediate-reference">
              Справка (с точностью +1 знак): {refFormatted}
            </span>
          </>
        );
      }
      if (isFractionalComposition && isFractionalUmtsikMethod(currentMethod?.name)) {
        const mainFormatted = roundValueForUmtsikFractional(String(value.value));
        const refFormatted = roundValueForUmtsikFractional(String(value.reference));
        return (
          <>
            <span className="calculation-intermediate-main">
              {mainFormatted}{' '}
              <span className="calculation-intermediate-used-badge">(используется)</span>
            </span>
            <span className="calculation-intermediate-reference">
              Справка (с точностью +1 знак): {refFormatted}
            </span>
          </>
        );
      }
      if (isFractionalComposition && isFractionalCondensateMethod(currentMethod?.name)) {
        const mainFormatted = roundValueForCondensateFractional(String(value.value), name);
        const refFormatted = roundValueForCondensateFractional(String(value.reference), name);
        return (
          <>
            <span className="calculation-intermediate-main">
              {mainFormatted}{' '}
              <span className="calculation-intermediate-used-badge">(используется)</span>
            </span>
            <span className="calculation-intermediate-reference">
              Справка (с точностью +1 знак): {refFormatted}
            </span>
          </>
        );
      }
      return (
        <>
          <span className="calculation-intermediate-main">
            {mainValueStr}{' '}
            <span className="calculation-intermediate-used-badge">(используется)</span>
          </span>
          <span className="calculation-intermediate-reference">
            Справка (с точностью +1 знак): {refValueStr}
          </span>
        </>
      );
    }

    // Старый формат (строка) - для обратной совместимости
    const valueStr = typeof value === 'string' ? value : String(value);
    if (isFractionalComposition && isFractionalOilMethod(currentMethod?.name)) {
      return roundValueForOilFractional(valueStr, name);
    }
    if (isFractionalComposition && isFractionalUmtsikMethod(currentMethod?.name)) {
      return roundValueForUmtsikFractional(valueStr);
    }
    if (isFractionalComposition && isFractionalCondensateMethod(currentMethod?.name)) {
      return roundValueForCondensateFractional(valueStr, name);
    }
    if (result.result) {
      return roundValue(valueStr, result.result);
    }
    return valueStr;
  };

  return (
    <div className="calculation-result-card">
      {!isFractionalComposition && (
        <div className="calculation-result-main">
          <p className="calculation-result-value">{getResultText()}</p>
        </div>
      )}

      {!isFractionalComposition && result.conditions_info && result.conditions_info.length > 0 && (
        <div className="calculation-result-section">
          {result.conditions_info.map(
            (condition, condIndex) =>
              condition.satisfied && (
                <div key={condIndex} className="calculation-condition">
                  <div className="calculation-condition-formula">
                    {condition.calculation_steps?.step2
                      ? formatFormula(condition.calculation_steps.step2)
                      : condition.formula
                        ? formatFormula(condition.formula)
                        : ''}
                  </div>

                  {condition.calculation_steps &&
                    (() => {
                      const stepsDisplay = getConvergenceStepsDisplayParts(
                        condition.calculation_steps
                      );
                      if (!stepsDisplay.original && !stepsDisplay.evaluated) {
                        return null;
                      }
                      return (
                        <div className="calculation-condition-steps">
                          {stepsDisplay.original && (
                            <div className="calculation-condition-step-line">
                              {stepsDisplay.original}
                            </div>
                          )}
                          {stepsDisplay.evaluated && (
                            <div className="calculation-condition-step-line calculation-condition-step-evaluated">
                              {stepsDisplay.evaluated}
                            </div>
                          )}
                        </div>
                      );
                    })()}

                  <div className="calculation-condition-result">
                    {getConvergenceLabel(condition.convergence_value)}
                  </div>
                </div>
              )
          )}
        </div>
      )}

      {result.intermediate_results && Object.keys(result.intermediate_results).length > 0 && (
        <div className="calculation-result-section">
          <p className="calculation-result-section-title">
            {isFractionalComposition ? 'Результат:' : 'Промежуточные результаты:'}
          </p>
          {Object.entries(result.intermediate_results).map(([name, value]) => {
            const field = currentMethod?.intermediate_data?.fields?.find(f => f.name === name);
            const unit = getIntermediateUnit(name);
            return (
              <div key={name} className="calculation-intermediate-item">
                <div className="calculation-intermediate-name">
                  <span>{name}</span>
                  {field?.description && (
                    <Tooltip title={field.description} placement="right">
                      <CircleHelpIcon
                        size={16}
                        className="calculation-intermediate-icon animated-icon"
                      />
                    </Tooltip>
                  )}
                </div>
                <div className="calculation-intermediate-value-container">
                  <div className="calculation-intermediate-value">
                    {formatIntermediateValue(name, value)}
                    {unit && <span className="calculation-intermediate-unit"> {unit}</span>}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default CalculationResultCard;

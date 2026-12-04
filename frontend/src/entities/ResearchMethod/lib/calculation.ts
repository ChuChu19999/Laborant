/** Подписи результатов сходимости. */
export const CONVERGENCE_LABELS = {
  custom: (value: string) => value,
  satisfactory: 'Удовлетворительно',
  unsatisfactory: 'Неудовлетворительно',
  absence: 'Отсутствие',
  traces: 'Следы',
};

/** Заменяет abs(...) на |...| для отображения формулы. */
export const processAbs = (formula: string): string => {
  let result = formula;
  let startIndex: number;
  while ((startIndex = result.indexOf('abs(')) !== -1) {
    let openBrackets = 1;
    let currentIndex = startIndex + 4;

    while (openBrackets > 0 && currentIndex < result.length) {
      if (result[currentIndex] === '(') openBrackets++;
      if (result[currentIndex] === ')') openBrackets--;
      currentIndex++;
    }

    if (openBrackets === 0) {
      const content = result.substring(startIndex + 4, currentIndex - 1);
      result =
        result.substring(0, startIndex) + '|' + content + '|' + result.substring(currentIndex);
    } else {
      break;
    }
  }
  return result;
};

/** Форматирует формулу сходимости для отображения пользователю. */
export const formatConvergenceFormula = (formula: string): string => {
  return processAbs(formula)
    .replace(/\*/g, '×')
    .replace(/\//g, '÷')
    .replace(/<=/g, '≤')
    .replace(/>=/g, '≥')
    .replace(/\./g, ',')
    .replace(/or/g, 'или')
    .replace(/and/g, 'и');
};

export interface ConvergenceStepDisplay {
  original?: string;
  evaluated?: string;
  type?: string;
  condition?: ConvergenceStepDisplay;
  conditions?: ConvergenceStepDisplay[];
}

export interface ConvergenceCalculationStepsDisplay {
  type?: string;
  step?: ConvergenceStepDisplay;
  steps?: ConvergenceStepDisplay[];
  step2?: string;
}

export interface ConvergenceStepsDisplayParts {
  original?: string;
  evaluated?: string;
}

/** Убирает дубликаты и пустые строки из списка. */
const uniqueNonEmpty = (items: (string | undefined)[]): string[] => {
  const seen = new Set<string>();
  const result: string[] = [];
  for (const item of items) {
    if (!item || seen.has(item)) {
      continue;
    }
    seen.add(item);
    result.push(item);
  }
  return result;
};

/** Убирает внешние скобки у строки. */
const stripOuterParens = (value: string): string => value.replace(/^\(|\)$/g, '').trim();

/** Собирает шаги сходимости, релевантные для отображения. */
const collectDisplaySteps = (
  calculationSteps: ConvergenceCalculationStepsDisplay
): ConvergenceStepDisplay[] => {
  if (calculationSteps.type === 'single' && calculationSteps.step) {
    return [calculationSteps.step];
  }

  if (calculationSteps.type === 'and' && calculationSteps.steps?.length) {
    const lastStep = calculationSteps.steps[calculationSteps.steps.length - 1];
    return lastStep ? [lastStep] : [];
  }

  if (calculationSteps.type === 'or' && calculationSteps.steps?.length) {
    const result: ConvergenceStepDisplay[] = [];
    for (const orStep of calculationSteps.steps) {
      if (orStep.type === 'and' && orStep.conditions?.length) {
        const lastCondition = orStep.conditions[orStep.conditions.length - 1];
        if (lastCondition) {
          result.push(lastCondition);
        }
      } else if (orStep.type === 'single' && orStep.condition) {
        result.push(orStep.condition);
      } else if (orStep.original || orStep.evaluated) {
        result.push(orStep);
      }
    }
    return result;
  }

  if (calculationSteps.steps?.length) {
    if (calculationSteps.type === 'and') {
      const lastStep = calculationSteps.steps[calculationSteps.steps.length - 1];
      return lastStep ? [lastStep] : [];
    }
    return calculationSteps.steps;
  }

  return [];
};

/** Объединяет части отображения через разделитель. */
const joinDisplayParts = (
  parts: string[],
  separator: string,
  wrapEach = false
): string | undefined => {
  if (parts.length === 0) {
    return undefined;
  }
  if (parts.length === 1) {
    return wrapEach ? `(${parts[0]})` : parts[0];
  }
  return parts.map(part => (wrapEach ? `(${part})` : part)).join(separator);
};

/** Сырое подставленное условие и вычисленные части на разных строках; одинаковые части не дублируются. */
export const getConvergenceStepsDisplayParts = (
  calculationSteps?: ConvergenceCalculationStepsDisplay
): ConvergenceStepsDisplayParts => {
  if (!calculationSteps) {
    return {};
  }

  const steps = collectDisplaySteps(calculationSteps);
  if (steps.length === 0) {
    return {};
  }

  const rawParts = uniqueNonEmpty(
    steps.map(step => (step.original ? formatConvergenceFormula(step.original) : undefined))
  );
  const evaluatedParts = uniqueNonEmpty(
    steps.map(step => (step.evaluated ? formatConvergenceFormula(step.evaluated) : undefined))
  );

  const rawLine = joinDisplayParts(rawParts, ' или ', false);
  const evaluatedLine = joinDisplayParts(evaluatedParts, ' или ', true);

  if (rawLine && evaluatedLine && stripOuterParens(rawLine) === stripOuterParens(evaluatedLine)) {
    return { evaluated: evaluatedLine };
  }

  return {
    original: rawLine,
    evaluated: evaluatedLine,
  };
};

/** Возвращает число знаков после запятой в строковом числе. */
export const getDecimalPlaces = (numStr: string): number => {
  if (!numStr) return 0;
  const parts = numStr.toString().split(',');
  return parts.length > 1 ? (parts[1]?.length ?? 0) : 0;
};

/** Округляет значение на один знак больше, чем у основного результата. */
export const roundValue = (value: string, mainResult: string): string => {
  const decimalPlaces = getDecimalPlaces(mainResult) + 1;
  const numValue = parseFloat(value.replace(',', '.'));
  return numValue.toFixed(decimalPlaces).replace('.', ',');
};

/** Проверить, что методика — фракционный состав. */
export const isFractionalCompositionMethod = (methodName?: string | null): boolean => {
  if (!methodName) return false;
  return methodName.toLowerCase().includes('фракционный состав');
};

/** Фракционный состав нефти. */
export const isFractionalOilMethod = (methodName?: string | null): boolean => {
  return methodName === 'Фракционный состав (нефть)';
};

/** Фракционный состав конденсата (ИЛНиНМ): температуры — целые °C. */
export const isFractionalCondensateMethod = (methodName?: string | null): boolean => {
  return methodName === 'Фракционный состав (конденсат)';
};

/** ФС УМТСиК (ДГКЛ, бензин, ДТ, КГС): температуры с шагом 0,5 °C. */
export const isFractionalUmtsikMethod = (methodName?: string | null): boolean => {
  return (
    isFractionalCompositionMethod(methodName) &&
    !isFractionalOilMethod(methodName) &&
    !isFractionalCondensateMethod(methodName)
  );
};

/** Привести название показателя фракционного состава к каноническому виду. */
export const normalizeFractionalKey = (key: string): string => {
  return key.replace(/н,к\./g, 'н.к.').replace(/Объемная/g, 'Объёмная');
};

const METHOD_FRACTIONAL_DGKL = 'Фракционный состав (ДГКЛ)';
const METHOD_FRACTIONAL_GASOLINE = 'Фракционный состав (бензин)';
const METHOD_FRACTIONAL_DIESEL = 'Фракционный состав (ДТ)';
const METHOD_FRACTIONAL_KGS = 'Фракционный состав (КГС)';

/** Δ = r/2,77×1,96 для ФС УМТСиК, округление half-up до 1 знака. */
const uncertaintyFromRepeatability = (r: number): string => {
  const raw = (r / 2.77) * 1.96;
  const rounded = Math.floor(raw * 10 + 0.5) / 10;
  return `±${rounded.toFixed(1).replace('.', ',')}`;
};

const UMTSİK_DGKL_R: Record<string, number> = {
  'Температура н.к.': 3.5,
  '5% отгона при температуре': 4.5,
  '10% отгона при температуре': 3,
  '50% отгона при температуре': 2.5,
  '90% отгона при температуре': 4,
  'Температура к.к.': 3.5,
};

const UMTSİK_GASOLINE_R: Record<string, number> = {
  И70: 3,
  И100: 2,
  И150: 2,
  'Температура к.к.': 4,
};

const UMTSİK_DIESEL_R: Record<string, number> = {
  'до 180 °C': 4,
  'до 360 °C': 3,
  Выход: 3,
};

/** Погрешность показателя ФС УМТСиК (как в backend fractional_umtsik_errors). */
export const umtsikFractionalErrorForField = (
  methodName: string | null | undefined,
  fieldName: string
): string => {
  const key = normalizeFractionalKey(fieldName);
  if (methodName === METHOD_FRACTIONAL_DGKL) {
    const r = UMTSİK_DGKL_R[key];
    if (r !== undefined) return uncertaintyFromRepeatability(r);
    if (key === 'Выход' || key === 'Объёмная доля отгона') return '±0,5';
    if (key === 'Остаток' || key === 'Объёмная доля остатка') return '±0,1';
    return '-';
  }
  if (methodName === METHOD_FRACTIONAL_GASOLINE) {
    const r = UMTSİK_GASOLINE_R[key];
    if (r !== undefined) return uncertaintyFromRepeatability(r);
    if (key === 'Остаток' || key === 'Объёмная доля остатка') return '±0,1';
    return '-';
  }
  if (methodName === METHOD_FRACTIONAL_DIESEL) {
    const r = UMTSİK_DIESEL_R[key];
    if (r !== undefined) return uncertaintyFromRepeatability(r);
    return '-';
  }
  if (methodName === METHOD_FRACTIONAL_KGS) {
    if (key === 'до 100 °C' || key === 'до 200 °C' || key === 'до 300 °C' || key === 'до 360 °C') {
      return '±1,4';
    }
    if (key === '90% отгона при температуре') return '±5';
    return '-';
  }
  return '-';
};

/** Округляет значение для фракционного состава нефти. */
export const roundValueForOilFractional = (value: string, fieldName: string): string => {
  const numValue = parseFloat(value.replace(',', '.'));

  if (
    fieldName === 'Температура н.к.' ||
    fieldName === '10% отгона при температуре' ||
    fieldName === '50% отгона при температуре'
  ) {
    return Math.round(numValue).toString();
  }

  return numValue.toFixed(1).replace('.', ',');
};

/** Округляет значение для фракционного состава конденсата. */
export const roundValueForCondensateFractional = (value: string, fieldName: string): string => {
  const numValue = parseFloat(value.replace(',', '.'));

  if (
    fieldName.toLowerCase().includes('температура') ||
    fieldName.toLowerCase().includes('отгона при температуре')
  ) {
    return Math.round(numValue).toString();
  }

  return numValue.toFixed(1).replace('.', ',');
};

/** Отформатировать значение ФС УМТСиК: всегда один знак (152 → 152,0; 131,5 → 131,5). */
export const roundValueForUmtsikFractional = (value: string): string => {
  const numValue = parseFloat(value.replace(',', '.'));
  if (Number.isNaN(numValue)) return value;
  return numValue.toFixed(1).replace('.', ',');
};

/** Определяет подпись параллели по описаниям полей карточки. */
export const getCardParallelLabel = (cardFields: { description?: string }[]): string | null => {
  if (!cardFields || cardFields.length === 0) return null;

  const descriptionText = cardFields
    .map(field => (field.description || '').toLowerCase())
    .join(' ');

  if (
    descriptionText.includes('первой параллели') ||
    descriptionText.includes('первая параллель') ||
    descriptionText.includes('первой параллель')
  ) {
    return 'Параллель 1';
  }
  if (
    descriptionText.includes('второй параллели') ||
    descriptionText.includes('вторая параллель') ||
    descriptionText.includes('второй параллель')
  ) {
    return 'Параллель 2';
  }
  if (
    descriptionText.includes('третьей параллели') ||
    descriptionText.includes('третья параллель') ||
    descriptionText.includes('третьей параллель')
  ) {
    return 'Параллель 3';
  }

  return null;
};

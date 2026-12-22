/** Подпись свёрнутой карточки поля ввода. */
export function inputFieldCollapseLabel(name: string, index: number, unit?: string): string {
  const title = name.trim() || `Переменная ${index + 1}`;
  const unitLabel = unit?.trim();
  return unitLabel ? `${title}, ${unitLabel}` : title;
}

/** Подпись свёрнутой карточки промежуточной переменной. */
export function intermediateFieldCollapseLabel(
  name: string,
  index: number,
  formula: string
): string {
  const title = name.trim() || `Промежуточная переменная ${index + 1}`;
  const formulaLabel = formula.trim();
  return formulaLabel ? `${title} = ${formulaLabel}` : title;
}

/** Подпись свёрнутой карточки условия повторяемости. */
export function convergenceCollapseLabel(formula: string, index: number): string {
  return formula.trim() || `Условие ${index + 1}`;
}

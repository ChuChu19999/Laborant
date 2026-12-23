/** Форматирует число для отображения, заменяя точку на запятую. */
export const formatNumberForDisplay = (value: string | number): string => {
  if (value === null || value === undefined) {
    return '';
  }
  return String(value).replace('.', ',');
};

/** Показать число с фиксированным числом знаков после запятой. */
export const formatNumberWithFixedDecimals = (
  value: string | number,
  decimalPlaces: number
): string => {
  const parsed = Number(String(value).replace(',', '.'));
  if (Number.isNaN(parsed)) {
    return formatNumberForDisplay(value);
  }
  return parsed.toFixed(decimalPlaces).replace('.', ',');
};

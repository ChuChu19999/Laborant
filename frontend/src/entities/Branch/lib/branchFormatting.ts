/** Отображение филиала в селектах: «Название (примечание|телефон)». */
export function formatBranchDisplay(
  branch: {
    name?: string | null;
    phone?: string | null;
    note?: string | null;
  },
  options?: { showNote?: boolean }
): string {
  const name = branch.name?.trim() || '';
  const note = options?.showNote ? branch.note?.trim() : undefined;
  const suffix = note || branch.phone?.trim();
  if (!name) {
    return suffix || '';
  }
  if (!suffix) {
    return name;
  }
  return `${name} (${suffix})`;
}

/** Строки для Tooltip с примечанием и местом деятельности филиала. */
export function getBranchExtraInfoLines(
  branch: {
    note?: string | null;
    customer_activity_place?: string | null;
  },
  options: { showNote?: boolean; showCustomerActivityPlace?: boolean }
): string[] {
  const lines: string[] = [];
  const place = options.showCustomerActivityPlace
    ? branch.customer_activity_place?.trim()
    : undefined;
  const note = options.showNote ? branch.note?.trim() : undefined;
  if (place) {
    lines.push(`Место осуществления деятельности заказчика: ${place}`);
  }
  if (note) {
    lines.push(`Примечание: ${note}`);
  }
  return lines;
}

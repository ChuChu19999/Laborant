/** Вернуть true, если символ — буква в верхнем регистре (латиница или кириллица). */
function isUpperLetter(char: string): boolean {
  return char.toLowerCase() !== char.toUpperCase() && char === char.toUpperCase();
}

/**
 * Понизить первую букву названия метода после имени группы, если это не аббревиатура.
 * «ПКЖ» (вторая буква заглавная) остаётся без изменений; «По ареометру» → «по ареометру».
 */
export function adjustMethodNameCaseAfterGroup(methodName: string): string {
  if (methodName.length < 2) {
    return methodName;
  }
  if (isUpperLetter(methodName.charAt(1))) {
    return methodName;
  }
  return `${methodName.charAt(0).toLowerCase()}${methodName.slice(1)}`;
}

/** Склеить имя группы и метода для подписи в списках и дереве. */
export function formatGroupedMethodDisplayName(groupName: string, methodName: string): string {
  return `${groupName} ${adjustMethodNameCaseAfterGroup(methodName)}`;
}

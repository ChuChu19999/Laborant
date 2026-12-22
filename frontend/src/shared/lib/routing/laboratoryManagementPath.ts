const ADMIN_DEPARTMENT_PATH = /^\/admin\/laboratory\/(\d+)\/department\/\d+(?:\/.*)?$/;
const ADMIN_LABORATORY_PATH = /^\/admin\/laboratory\/\d+(?:\/.*)?$/;

/** Собрать путь экрана выбора подразделений лаборатории. */
export function buildLaboratoryDepartmentsPath(laboratoryId: number): string {
  const params = new URLSearchParams({
    viewMode: 'departments',
    laboratoryId: String(laboratoryId),
  });
  return `/laboratory-management?${params.toString()}`;
}

/** Вернуть путь управления лабораториями на уровень выше текущего admin-экрана. */
export function getLaboratoryManagementPathFromAdmin(pathname: string): string | null {
  const departmentMatch = ADMIN_DEPARTMENT_PATH.exec(pathname);
  const laboratoryIdRaw = departmentMatch?.[1];
  if (laboratoryIdRaw) {
    const laboratoryId = Number(laboratoryIdRaw);
    if (Number.isFinite(laboratoryId)) {
      return buildLaboratoryDepartmentsPath(laboratoryId);
    }
  }
  if (ADMIN_LABORATORY_PATH.test(pathname)) {
    return '/laboratory-management';
  }
  return null;
}

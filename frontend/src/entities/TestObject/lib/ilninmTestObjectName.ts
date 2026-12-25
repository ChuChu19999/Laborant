import { ILNINM_LABORATORY_NAME, ILNINM_TEST_OBJECT_NAME_FRAGMENTS } from './testObjectHints';
import type { LaboratoryWithDepartments } from '@/entities/Laboratory/@x/TestObject';
import type { VisibilityScope } from '@/entities/Role/@x/TestObject';

/** Проверить, что объект испытаний будет виден лаборатории ИЛНиНМ. */
export function isTestObjectVisibleToIlninm(
  visibilityScope: VisibilityScope,
  labsWithDepartments: LaboratoryWithDepartments[]
): boolean {
  const laboratoryIds = visibilityScope.laboratory_ids ?? [];
  const departmentIds = visibilityScope.department_ids ?? [];
  if (laboratoryIds.length === 0 && departmentIds.length === 0) {
    return true;
  }

  const ilninm = labsWithDepartments.find(item => item.laboratory.name === ILNINM_LABORATORY_NAME);
  if (!ilninm) {
    return false;
  }

  if (laboratoryIds.includes(ilninm.laboratory.id)) {
    return true;
  }

  const ilninmDepartmentIds = new Set(ilninm.departments.map(department => department.id));
  return departmentIds.some(departmentId => ilninmDepartmentIds.has(departmentId));
}

/** Проверить, что наименование содержит фрагмент отчётов ИЛНиНМ. */
export function testObjectNameMatchesIlninmReport(name: string): boolean {
  const normalized = name.trim().toLowerCase();
  if (!normalized) {
    return false;
  }
  return ILNINM_TEST_OBJECT_NAME_FRAGMENTS.some(fragment => normalized.includes(fragment));
}

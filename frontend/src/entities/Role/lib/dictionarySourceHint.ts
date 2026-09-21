import { checkPermission } from './permissions/checkPermission';
import { resolvePermissionsForScope } from './permissions/roleScopes';
import type { RolePermissions } from './permissionsConfig';
import type { UserPermissions } from '../api/permissionTypes';

/** Ключ справочника, из которого поле берёт значения. */
export type DictionarySourceKey =
  | 'sample_types'
  | 'test_purposes'
  | 'test_objects'
  | 'sampling_locations'
  | 'equipment'
  | 'laboratory_management'
  | 'research_methods';

type DictionaryAccessMode = 'crud' | 'laboratory_management' | 'admin_only';

interface DictionarySourceConfig {
  pageTitle: string;
  basePath: string;
  /** Добавлять laboratory/department в URL. */
  scoped: boolean;
  accessMode: DictionaryAccessMode;
  resource?: keyof RolePermissions;
}

export const DICTIONARY_SOURCES: Record<DictionarySourceKey, DictionarySourceConfig> = {
  sample_types: {
    pageTitle: 'Типы проб',
    basePath: '/sample-types',
    scoped: true,
    accessMode: 'crud',
    resource: 'sample_types',
  },
  test_purposes: {
    pageTitle: 'Цели испытаний',
    basePath: '/test-purposes',
    scoped: true,
    accessMode: 'crud',
    resource: 'test_purposes',
  },
  test_objects: {
    pageTitle: 'Объекты испытаний',
    basePath: '/test-objects',
    scoped: false,
    accessMode: 'admin_only',
    resource: 'test_objects',
  },
  sampling_locations: {
    pageTitle: 'Места отбора проб',
    basePath: '/sampling-locations',
    scoped: true,
    accessMode: 'crud',
    resource: 'sampling_locations',
  },
  equipment: {
    pageTitle: 'Приборы',
    basePath: '/equipment',
    scoped: true,
    accessMode: 'crud',
    resource: 'equipment',
  },
  laboratory_management: {
    pageTitle: 'Управление лабораториями',
    basePath: '/laboratory-management',
    scoped: false,
    accessMode: 'laboratory_management',
  },
  research_methods: {
    pageTitle: 'Методы исследования',
    basePath: '/admin/laboratory',
    scoped: true,
    accessMode: 'laboratory_management',
  },
};

/** Собрать путь к странице справочника с учётом лаборатории и подразделения. */
export function buildDictionarySourcePath(
  source: DictionarySourceKey,
  laboratoryId?: number | null,
  departmentId?: number | null
): string {
  const config = DICTIONARY_SOURCES[source];
  if (!config.scoped || laboratoryId == null) {
    return config.basePath;
  }

  if (config.basePath === '/admin/laboratory') {
    if (departmentId != null) {
      return `/admin/laboratory/${laboratoryId}/department/${departmentId}`;
    }
    return `/admin/laboratory/${laboratoryId}`;
  }

  if (departmentId != null) {
    return `${config.basePath}/laboratory/${laboratoryId}/department/${departmentId}`;
  }
  return `${config.basePath}/laboratory/${laboratoryId}`;
}

/** Проверить доступ к странице справочника (как ProtectedRoute + useCan). */
export function canAccessDictionarySource(
  source: DictionarySourceKey,
  permissionsData: UserPermissions,
  laboratoryId?: number | null,
  departmentId?: number | null
): boolean {
  if (permissionsData.is_admin) {
    return true;
  }
  if (!permissionsData.access_granted) {
    return false;
  }

  const config = DICTIONARY_SOURCES[source];

  if (config.accessMode === 'admin_only') {
    return false;
  }

  if (config.accessMode === 'laboratory_management') {
    return checkPermission(permissionsData.permissions, 'laboratory_management');
  }

  const resource = config.resource;
  if (!resource) {
    return false;
  }

  if (laboratoryId != null || departmentId != null) {
    const scoped = resolvePermissionsForScope(permissionsData.scopes, laboratoryId, departmentId);
    if (!scoped) {
      return false;
    }
    return checkPermission(scoped, resource, 'read');
  }

  return checkPermission(permissionsData.permissions, resource, 'read');
}

/** Пользователь с типом роли «инженер» (для текста про отсутствие доступа). */
export function isDictionaryHintEngineer(roleTypes: string[]): boolean {
  return roleTypes.includes('engineer');
}

export const DICTIONARY_HINT_NO_ACCESS_DEFAULT =
  'У вас нет доступа к этой странице. Обратитесь к инженеру лаборатории или администратору системы';

export const DICTIONARY_HINT_NO_ACCESS_ENGINEER =
  'У вас нет доступа к этой странице. Обратитесь к администратору системы';

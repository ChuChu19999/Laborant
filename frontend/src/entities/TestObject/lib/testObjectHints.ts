export const TEST_OBJECT_CREATE_HINT =
  'После использования объекта наименование и тег изменить будет нельзя.';

export const TEST_OBJECT_IDENTITY_LOCKED_HINT =
  'Наименование и тег нельзя изменить: объект уже используется в пробах, нормах НД или методах. Иначе перестанут сходиться расчёты, протоколы и отчёты.';

export const TEST_OBJECT_DELETE_HINT =
  'Объект исчезнет из списков для новых проб, норм и методов. Уже созданные пробы сохранят этот объект, с ними можно будет работать как раньше.';

export const TEST_OBJECT_ABBREVIATION_HINT =
  'Изменение повлияет на номер только у новых протоколов. Уже оформленные протоколы сохранят прежний номер.';

export const TEST_OBJECT_VISIBILITY_HINT =
  'Объект пропадёт из формы новой пробы в скрытых лабораториях. Уже созданные пробы не изменятся.';

export const TEST_OBJECT_REMOVED_FROM_CATALOG_MARK = 'удалён из справочника';

export const ILNINM_LABORATORY_NAME = 'ИЛНиНМ';

export const ILNINM_TEST_OBJECT_NAME_FRAGMENTS = [
  'нефть калибровочная',
  'нефть',
  'дизельное топливо',
  'ингибитор коррозии',
  'нефтегазоконденсатная смесь',
] as const;

export const ILNINM_TEST_OBJECT_NAME_WARNING =
  'Наименование содержит фрагмент, по которому отчёты ИЛНиНМ отбирают пробы. После начала использования объект нельзя будет переименовать. Проверьте, что название не попадёт в чужие строки отчёта.';

/** Подпись объекта испытаний с пометкой, если его уже нет в справочнике. */
export function formatTestObjectCatalogLabel(name: string, removedFromCatalog: boolean): string {
  if (!removedFromCatalog) {
    return name;
  }
  return `${name} (${TEST_OBJECT_REMOVED_FROM_CATALOG_MARK})`;
}

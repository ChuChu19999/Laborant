import { branchKeys } from '@/entities/Branch/@x/TestObject';
import { notify } from '@/shared/lib/notify';
import { useAutoInvalidateMutation } from '@/shared/model';
import {
  type TestObjectCatalogItem,
  type TestObjectCreate,
  testObjectKeys,
  testObjectsApi,
  type TestObjectUpdate,
} from '../api';

const hasVisibilityScope = (scope?: { laboratory_ids?: number[]; department_ids?: number[] }) => {
  if (!scope) {
    return false;
  }
  return (scope.laboratory_ids?.length ?? 0) > 0 || (scope.department_ids?.length ?? 0) > 0;
};

const BIND_HINT =
  'Привяжите объект испытаний к филиалам на странице «Места отбора проб», иначе он не появится в форме пробы.';

/** Создаёт объект испытаний. */
export const useCreateTestObject = () => {
  return useAutoInvalidateMutation<TestObjectCatalogItem, unknown, TestObjectCreate>(
    data => testObjectsApi.createTestObject(data),
    [testObjectKeys.all, branchKeys.all],
    {
      onSuccess: (_data, variables) => {
        notify.success('Объект испытаний успешно добавлен');
        if (hasVisibilityScope(variables.visibility_scope)) {
          notify.info(BIND_HINT);
        }
      },
    }
  );
};

/** Обновляет объект испытаний. */
export const useUpdateTestObject = () => {
  return useAutoInvalidateMutation<
    TestObjectCatalogItem,
    unknown,
    { id: number; data: TestObjectUpdate }
  >(
    ({ id, data }) => testObjectsApi.updateTestObject(id, data),
    [testObjectKeys.all, branchKeys.all],
    {
      onSuccess: (_data, variables) => {
        notify.success('Объект испытаний успешно обновлён');
        if (
          variables.data.visibility_scope &&
          hasVisibilityScope(variables.data.visibility_scope)
        ) {
          notify.info(BIND_HINT);
        }
      },
    }
  );
};

/** Удаляет объект испытаний. */
export const useDeleteTestObject = () => {
  return useAutoInvalidateMutation<void, unknown, number>(
    id => testObjectsApi.deleteTestObject(id),
    [testObjectKeys.all, branchKeys.all],
    {
      onSuccess: () => {
        notify.success('Объект испытаний успешно удалён');
      },
    }
  );
};

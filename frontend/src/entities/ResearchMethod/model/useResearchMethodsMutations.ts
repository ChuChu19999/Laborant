import { notify } from '@/shared/lib/notify';
import { useAutoInvalidateMutation } from '@/shared/model';
import {
  researchApi,
  type ResearchMethod,
  type ResearchMethodCreate,
  type ResearchMethodGroup,
  type ResearchMethodGroupCreate,
  researchMethodGroupKeys,
  researchMethodKeys,
} from '../api';

/** Создаёт метод исследования. */
export const useCreateResearchMethod = () => {
  return useAutoInvalidateMutation<ResearchMethod, unknown, ResearchMethodCreate>(
    data => researchApi.createResearchMethod(data),
    [researchMethodKeys.all],
    {
      onSuccess: () => {
        notify.success('Метод исследования успешно добавлен');
      },
    }
  );
};

/** Обновляет метод исследования. */
export const useUpdateResearchMethod = () => {
  return useAutoInvalidateMutation<
    ResearchMethod,
    unknown,
    { id: number; data: Partial<ResearchMethodCreate> }
  >(({ id, data }) => researchApi.updateResearchMethod(id, data), [researchMethodKeys.all], {
    onSuccess: () => {
      notify.success('Метод исследования успешно обновлён');
    },
  });
};

/** Удаляет метод исследования. */
export const useDeleteResearchMethod = () => {
  return useAutoInvalidateMutation<void, unknown, number>(
    id => researchApi.deleteResearchMethod(id),
    [researchMethodKeys.all],
    {
      onSuccess: () => {
        notify.success('Метод исследования удалён');
      },
    }
  );
};

/** Создаёт группу методов исследования. */
export const useCreateResearchMethodGroup = () => {
  return useAutoInvalidateMutation<ResearchMethodGroup, unknown, ResearchMethodGroupCreate>(
    data => researchApi.createResearchMethodGroup(data),
    [researchMethodGroupKeys.all],
    {
      onSuccess: () => {
        notify.success('Группа методов исследования успешно добавлена');
      },
    }
  );
};

/** Удаляет группу методов исследования. */
export const useDeleteResearchMethodGroup = () => {
  return useAutoInvalidateMutation<void, unknown, number>(
    id => researchApi.deleteResearchMethodGroup(id),
    [researchMethodGroupKeys.all, researchMethodKeys.all],
    {
      onSuccess: () => {
        notify.success('Группа методов исследования удалена');
      },
    }
  );
};

/** Заменяет метод новой версией (создаёт новый, обновляет группу, затем удаляет старый). */
export const useReplaceResearchMethod = () => {
  return useAutoInvalidateMutation<
    ResearchMethod,
    unknown,
    {
      editMethodId: number;
      data: ResearchMethodCreate;
      groupId?: number;
    }
  >(
    async ({ editMethodId, data, groupId }) => {
      let groupMethodIds: number[] | null = null;
      if (groupId != null) {
        const group = await researchApi.getResearchMethodGroup(groupId, {
          include_deleted: true,
        });
        groupMethodIds = group.methods.map(m => m.id);
      }
      // Сначала создаём новую версию: при ошибке валидации старый метод и группа не страдают.
      const response = await researchApi.createResearchMethod(data);
      if (groupId != null && groupMethodIds != null) {
        const newMethodIds = groupMethodIds.map(id => (id === editMethodId ? response.id : id));
        // Старая версия остаётся в связях группы (после удаления ниже).
        if (!newMethodIds.includes(editMethodId)) {
          newMethodIds.push(editMethodId);
        }
        await researchApi.updateResearchMethodGroup(groupId, { method_ids: newMethodIds });
      }
      await researchApi.deleteResearchMethod(editMethodId);
      return response;
    },
    [researchMethodKeys.all, researchMethodGroupKeys.all],
    {
      onSuccess: () => {
        notify.success('Метод исследования успешно обновлён');
      },
    }
  );
};

/** Пакетно обновляет порядок сортировки методов и групп. */
export const useBatchUpdateSortOrder = () => {
  return useAutoInvalidateMutation<
    void,
    unknown,
    { id: number; type: 'method' | 'group'; sort_order: number }[]
  >(
    items => researchApi.batchUpdateSortOrder(items),
    [researchMethodKeys.all, researchMethodGroupKeys.all],
    {
      onSuccess: () => {
        notify.success('Порядок сортировки успешно обновлён');
      },
    }
  );
};

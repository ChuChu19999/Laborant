import { keepPreviousData } from '@tanstack/react-query';
import { useAutoRefetchQuery } from '@/shared/model';
import { protocolKeys, protocolsApi, type ProtocolTemplate } from '../api';

/** Загружает доступные шаблоны протоколов для select. */
export const useAvailableProtocolTemplates = (
  laboratoryId: number | undefined,
  departmentId: number | undefined,
  enabled = true,
  includeDeleted = false
) => {
  const isQueryEnabled = enabled && laboratoryId != null;
  return useAutoRefetchQuery<ProtocolTemplate[]>(
    protocolKeys.templates.available(laboratoryId, departmentId, includeDeleted),
    () => {
      if (laboratoryId == null) {
        return Promise.reject(new Error('Laboratory id is required'));
      }
      return protocolsApi.getAvailableProtocolTemplates(laboratoryId, departmentId, includeDeleted);
    },
    { enabled: isQueryEnabled, placeholderData: keepPreviousData }
  );
};

/** Загружает шаблон протокола по идентификатору. */
export const useProtocolTemplate = (templateId: number | null | undefined, enabled = true) => {
  const isQueryEnabled = enabled && templateId != null;
  return useAutoRefetchQuery<ProtocolTemplate>(
    protocolKeys.templates.detail(templateId),
    () => {
      if (templateId == null) {
        return Promise.reject(new Error('Protocol template id is required'));
      }
      return protocolsApi.getProtocolTemplate(templateId);
    },
    { enabled: isQueryEnabled, placeholderData: keepPreviousData }
  );
};

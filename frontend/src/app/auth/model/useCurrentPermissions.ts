import { useQuery } from '@tanstack/react-query';
import { defaultRolePermissions, type UserPermissions } from '@/entities/Role';
import { userRoleApi } from '../api/userRole';
import { userRoleKeys } from '../api/userRoleKeys';

interface UseCurrentPermissionsProps {
  isAuthReady: boolean;
}

interface UseCurrentPermissionsResult {
  isLoading: boolean;
  error: Error | null;
  data: UserPermissions;
  accessGranted: boolean;
  isAdmin: boolean;
  refetch: () => void;
}

/** Права «отказ» до загрузки ответа /user-roles/me/. */
const deniedDefaults = (): UserPermissions => ({
  access_granted: false,
  is_admin: false,
  role_names: [],
  role_types: [],
  scopes: [],
  permissions: defaultRolePermissions(),
  visibility_scope: {
    laboratory_ids: [],
    department_ids: [],
  },
});

/** Загружает права текущего пользователя после готовности auth. */
export const useCurrentPermissions = ({
  isAuthReady,
}: UseCurrentPermissionsProps): UseCurrentPermissionsResult => {
  const query = useQuery({
    queryKey: userRoleKeys.me(),
    queryFn: () => userRoleApi.getMyPermissions(),
    enabled: isAuthReady,
    staleTime: 5 * 60 * 1000,
    retry: 1,
    // Фновый refetch не должен размонтировать приложение через LoadingPage.
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  });

  const data = query.data ?? deniedDefaults();

  // Только первый запрос без данных. isFetching на фоне не трогаем UI:
  // иначе App снова крутит LoadingPage и сбрасывает черновики форм.
  const isLoading = query.data == null && (!isAuthReady || query.isFetching);

  return {
    isLoading,
    error: query.error instanceof Error ? query.error : null,
    data,
    accessGranted: data.access_granted,
    isAdmin: data.is_admin,
    refetch: () => {
      void query.refetch();
    },
  };
};

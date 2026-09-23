import { useEffect, useMemo, useState } from 'react';
import { useBranchTestObjects, useReplaceBranchTestObjects, type Branch } from '@/entities/Branch';
import { useTestObjectsForSelect } from '@/entities/TestObject';
import { extractErrorMessage } from '@/shared/lib/errors';
import { notify } from '@/shared/lib/notify';

export type UseBindBranchTestObjectsModalParams = {
  open: boolean;
  branch: Branch | null;
  laboratoryId: number;
  departmentId?: number;
  onClose: () => void;
  onSuccess?: () => void;
};

/** Оркестрация модалки привязки объектов испытаний к филиалу. */
export const useBindBranchTestObjectsModal = ({
  open,
  branch,
  laboratoryId,
  departmentId,
  onClose,
  onSuccess,
}: UseBindBranchTestObjectsModalParams) => {
  const replaceMutation = useReplaceBranchTestObjects();
  const { data: available = [], isLoading: availableLoading } = useTestObjectsForSelect(
    laboratoryId,
    departmentId,
    open && !!branch
  );
  const { data: linked, isLoading: linkedLoading } = useBranchTestObjects(
    branch?.id,
    open && !!branch
  );
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [loading, setLoading] = useState(false);

  const options = useMemo(
    () => available.map(item => ({ value: item.id, label: item.name })),
    [available]
  );

  useEffect(() => {
    if (open && linked) {
      setSelectedIds(linked.items.map(item => item.id));
    }
  }, [open, linked]);

  const handleSave = async () => {
    if (!branch?.id) {
      return;
    }
    try {
      setLoading(true);
      await replaceMutation.mutateAsync({
        branchId: branch.id,
        testObjectIds: selectedIds,
      });
      onSuccess?.();
      onClose();
    } catch (error: unknown) {
      notify.error(extractErrorMessage(error, 'Не удалось сохранить привязки'));
    } finally {
      setLoading(false);
    }
  };

  const handleClose = () => {
    if (loading) {
      return;
    }
    onClose();
  };

  return {
    selectedIds,
    setSelectedIds,
    options,
    optionsLoading: availableLoading || linkedLoading,
    handleSave,
    handleClose,
    branchName: branch?.name || '',
  };
};

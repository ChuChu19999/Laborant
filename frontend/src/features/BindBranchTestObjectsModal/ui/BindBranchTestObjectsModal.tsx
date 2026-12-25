import { FormField } from '@/shared/ui/FormField';
import { Select } from '@/shared/ui/FormItems';
import { Modal } from '@/shared/ui/Modal';
import { useBindBranchTestObjectsModal } from '../model/useBindBranchTestObjectsModal';
import type { Branch } from '@/entities/Branch';
import './BindBranchTestObjectsModal.css';

interface BindBranchTestObjectsModalProps {
  open: boolean;
  branch: Branch | null;
  laboratoryId: number;
  departmentId?: number;
  onClose: () => void;
  onSuccess?: () => void;
}

const BindBranchTestObjectsModal = ({
  open,
  branch,
  laboratoryId,
  departmentId,
  onClose,
  onSuccess,
}: BindBranchTestObjectsModalProps) => {
  const modal = useBindBranchTestObjectsModal({
    open,
    branch,
    laboratoryId,
    departmentId,
    onClose,
    onSuccess,
  });

  if (!open || !branch) {
    return null;
  }

  return (
    <Modal
      header={`Объекты испытаний: ${modal.branchName}`}
      onClose={modal.handleClose}
      onCancel={modal.handleClose}
      onSave={modal.handleSave}
      saveButtonText="Сохранить"
      showEditButton={false}
      editable={false}
      modalWidth="550"
    >
      <FormField
        label="Объекты испытаний"
        itemClassName="bind-branch-test-objects-field"
        tooltip="Только выбранные объекты будут доступны при добавлении пробы с этим филиалом."
      >
        {fieldId => (
          <Select
            id={fieldId}
            mode="multiple"
            allowClear
            showSearch
            optionFilterProp="label"
            loading={modal.optionsLoading}
            placeholder="Выберите объекты испытаний"
            value={modal.selectedIds}
            options={modal.options}
            onChange={next => modal.setSelectedIds(next as number[])}
            style={{ width: '100%' }}
          />
        )}
      </FormField>
    </Modal>
  );
};

export default BindBranchTestObjectsModal;

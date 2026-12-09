import { BindBranchTestObjectsModal } from '@/features/BindBranchTestObjectsModal';
import { CreateBranchModal } from '@/features/CreateBranchModal';
import { CreateSamplingLocationModal } from '@/features/CreateSamplingLocationModal';
import { CreateWellModeModal } from '@/features/CreateWellModeModal';
import { DeleteBranchModal } from '@/features/DeleteBranchModal';
import { DeleteSamplingLocationModal } from '@/features/DeleteSamplingLocationModal';
import { DeleteWellModeModal } from '@/features/DeleteWellModeModal';
import { EditBranchModal } from '@/features/EditBranchModal';
import { EditSamplingLocationModal } from '@/features/EditSamplingLocationModal';
import { EditWellModeModal } from '@/features/EditWellModeModal';
import { getBranchExtraInfoLines, type Branch } from '@/entities/Branch';
import { getSamplingLocationsPageHint } from '@/entities/Role';
import { Button } from '@/shared/ui/Button';
import {
  PlusOutlined,
  EditOutlined,
  DeleteOutlined,
  BankOutlined,
  EnvironmentOutlined,
  DashboardOutlined,
  ExperimentOutlined,
} from '@/shared/ui/icons';
import { Layout } from '@/shared/ui/Layout';
import { NavigationBar } from '@/shared/ui/NavigationBar';
import { PageHint } from '@/shared/ui/PageHint';
import { Spin } from '@/shared/ui/Spin';
import { Tooltip } from '@/shared/ui/Tooltip';
import type { SamplingLocationsPanelModalsApi } from '../model/useSamplingLocationsPanelModals';
import type { SamplingLocation } from '@/entities/SamplingLocation';
import type { WellMode } from '@/entities/WellMode';
import type { ReactNode } from 'react';

type BreadcrumbItem = { label: string; onClick?: () => void };

interface BranchExtraInfoIconProps {
  branch: Branch;
  canShowNote: boolean;
  canShowCustomerActivityPlace: boolean;
}

/** Иконка с Tooltip: примечание и/или место деятельности, если заполнены и разрешены. */
const BranchExtraInfoIcon = ({
  branch,
  canShowNote,
  canShowCustomerActivityPlace,
}: BranchExtraInfoIconProps): ReactNode => {
  const lines = getBranchExtraInfoLines(branch, {
    showNote: canShowNote,
    showCustomerActivityPlace: canShowCustomerActivityPlace,
  });
  if (lines.length === 0) {
    return null;
  }
  return (
    <Tooltip
      title={
        <div className="sampling-locations-branch-extra-tooltip">
          {lines.map(line => (
            <div key={line}>{line}</div>
          ))}
        </div>
      }
      placement="top"
    >
      <EnvironmentOutlined className="sampling-locations-branch-place-icon" />
    </Tooltip>
  );
};

interface SamplingLocationsWorkspaceViewProps {
  title: string;
  breadcrumbs: BreadcrumbItem[];
  onBack: () => void;
  labId: number;
  deptId: number | undefined;
  terminologyLabel: string;
  canCreate: boolean;
  canUpdate: boolean;
  canDelete: boolean;
  canShowPhone: boolean;
  canShowNote: boolean;
  canShowCustomerActivityPlace: boolean;
  selectedBranch: Branch | null;
  onSelectBranch: (branch: Branch) => void;
  branches: Branch[];
  samplingLocations: SamplingLocation[];
  wellModes: WellMode[];
  isSamplingLocationsLoading: boolean;
  isSamplingLocationsPlaceholder: boolean;
  isWellModesLoading: boolean;
  isWellModesPlaceholder: boolean;
  modals: SamplingLocationsPanelModalsApi;
}

const SamplingLocationsWorkspaceView = ({
  title,
  breadcrumbs,
  onBack,
  labId,
  deptId,
  terminologyLabel,
  canCreate,
  canUpdate,
  canDelete,
  canShowPhone,
  canShowNote,
  canShowCustomerActivityPlace,
  selectedBranch,
  onSelectBranch,
  branches,
  samplingLocations,
  wellModes,
  isSamplingLocationsLoading,
  isSamplingLocationsPlaceholder,
  isWellModesLoading,
  isWellModesPlaceholder,
  modals,
}: SamplingLocationsWorkspaceViewProps) => {
  return (
    <Layout title={title}>
      <NavigationBar breadcrumbs={breadcrumbs} onBack={onBack} showBack={true} />
      <div className="sampling-locations-workspace-top">
        <PageHint>{getSamplingLocationsPageHint(terminologyLabel)}</PageHint>
      </div>

      <div className="sampling-locations-workspace">
        <div className="sampling-locations-branches">
          <div className="sampling-locations-branches-header">
            <h3 className="sampling-locations-branches-title">Филиалы</h3>
            {canCreate && (
              <Button
                unwrapped
                aria-label="добавить филиал"
                type="text"
                size="small"
                className="sampling-locations-branches-add-button"
                onClick={modals.openCreateBranchModal}
                icon={<PlusOutlined className="sampling-locations-branches-add-icon" />}
              />
            )}
          </div>
          <div className="sampling-locations-branches-content">
            {branches.length === 0 ? (
              <div className="sampling-locations-empty-text">Нет филиалов</div>
            ) : (
              <div className="sampling-locations-branches-list">
                {branches.map(branch => (
                  <div
                    key={branch.id}
                    className={`sampling-locations-branch-item${
                      selectedBranch?.id === branch.id
                        ? ' sampling-locations-branch-item--active'
                        : ''
                    }`}
                    role="button"
                    tabIndex={0}
                    onClick={() => onSelectBranch(branch)}
                    onKeyDown={e => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        onSelectBranch(branch);
                      }
                    }}
                  >
                    <div className="sampling-locations-branch-item-button">
                      <div className="sampling-locations-branch-item-main">
                        <div className="sampling-locations-branch-item-icon">
                          <BankOutlined />
                        </div>
                        <div>
                          <span className="sampling-locations-branch-name-row">
                            <span className="sampling-locations-branch-name">{branch.name}</span>
                            <BranchExtraInfoIcon
                              branch={branch}
                              canShowNote={canShowNote}
                              canShowCustomerActivityPlace={canShowCustomerActivityPlace}
                            />
                          </span>
                          {canShowPhone && branch.phone ? (
                            <span className="sampling-locations-branch-phone">{branch.phone}</span>
                          ) : null}
                        </div>
                      </div>
                    </div>
                    <div className="sampling-locations-branch-item-actions">
                      {canUpdate && (
                        <Tooltip title="Объекты испытаний" placement="top">
                          <Button
                            type="text"
                            size="small"
                            icon={<ExperimentOutlined />}
                            onClick={e => {
                              e.stopPropagation();
                              modals.handleBindTestObjects(branch);
                            }}
                            className="sampling-locations-edit-button"
                          />
                        </Tooltip>
                      )}
                      {canUpdate && (
                        <Button
                          type="text"
                          size="small"
                          icon={<EditOutlined />}
                          onClick={e => {
                            e.stopPropagation();
                            modals.handleEditBranch(branch);
                          }}
                          className="sampling-locations-edit-button"
                        />
                      )}
                      {canDelete && (
                        <Button
                          type="text"
                          size="small"
                          icon={<DeleteOutlined />}
                          danger
                          onClick={e => {
                            e.stopPropagation();
                            modals.handleDeleteBranch(branch);
                          }}
                        />
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="sampling-locations-branch-content">
          {!selectedBranch ? (
            <div className="sampling-locations-placeholder">
              <h3>Выберите филиал</h3>
              <p>
                Справа появятся места отбора проб и {terminologyLabel.toLowerCase()} этого филиала.
              </p>
            </div>
          ) : (
            <>
              <div className="sampling-locations-branch-banner">
                <div>
                  <h2 className="sampling-locations-branch-banner-title">
                    <span className="sampling-locations-list-title-row">
                      {selectedBranch.name}
                      <BranchExtraInfoIcon
                        branch={selectedBranch}
                        canShowNote={canShowNote}
                        canShowCustomerActivityPlace={canShowCustomerActivityPlace}
                      />
                    </span>
                  </h2>
                  {canShowPhone && selectedBranch.phone ? (
                    <p className="sampling-locations-list-subtitle">
                      Телефон: {selectedBranch.phone}
                    </p>
                  ) : null}
                </div>
              </div>

              <div className="sampling-locations-branch-columns">
                <section className="sampling-locations-branch-column">
                  <div className="sampling-locations-list-header">
                    <h3 className="sampling-locations-list-title">Места отбора проб</h3>
                    <div className="sampling-locations-add-button-container">
                      {canCreate && (
                        <Button
                          type="primary"
                          icon={<PlusOutlined />}
                          size="small"
                          className="sampling-locations-add-button"
                          onClick={modals.openCreateLocationModal}
                        >
                          Добавить место отбора пробы
                        </Button>
                      )}
                    </div>
                  </div>

                  {selectedBranch &&
                  (isSamplingLocationsLoading || isSamplingLocationsPlaceholder) ? (
                    <div className="sampling-locations-empty sampling-locations-column-spinner">
                      <Spin spinning>
                        <div
                          className="sampling-locations-column-spinner-placeholder"
                          aria-hidden
                        />
                      </Spin>
                    </div>
                  ) : samplingLocations.length === 0 ? (
                    <div className="sampling-locations-empty">
                      <h4>Нет мест отбора проб</h4>
                      <p>
                        Добавьте первое место отбора пробы, нажав на кнопку «Добавить место отбора
                        пробы».
                      </p>
                    </div>
                  ) : (
                    <div className="sampling-locations-list">
                      {samplingLocations.map(location => (
                        <div key={location.id} className="sampling-locations-item">
                          <div className="sampling-locations-item-main">
                            <div className="sampling-locations-item-icon">
                              <EnvironmentOutlined />
                            </div>
                            <div>
                              <div className="sampling-locations-item-name">{location.name}</div>
                            </div>
                          </div>
                          <div className="sampling-locations-item-actions">
                            {canUpdate && (
                              <Button
                                type="text"
                                size="small"
                                icon={<EditOutlined />}
                                onClick={() => modals.handleEditLocation(location)}
                                className="sampling-locations-edit-button"
                              />
                            )}
                            {canDelete && (
                              <Button
                                type="text"
                                size="small"
                                icon={<DeleteOutlined />}
                                danger
                                onClick={() => modals.handleDeleteLocation(location)}
                              />
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </section>

                <section className="sampling-locations-branch-column">
                  <div className="sampling-locations-list-header">
                    <h3 className="sampling-locations-list-title">{terminologyLabel}</h3>
                    <div className="sampling-locations-add-button-container">
                      {canCreate && (
                        <Button
                          type="primary"
                          icon={<PlusOutlined />}
                          size="small"
                          className="sampling-locations-add-button"
                          onClick={modals.openCreateWellModeModal}
                        >
                          Добавить {terminologyLabel.toLowerCase()}
                        </Button>
                      )}
                    </div>
                  </div>

                  {selectedBranch && (isWellModesLoading || isWellModesPlaceholder) ? (
                    <div className="sampling-locations-empty sampling-locations-column-spinner">
                      <Spin spinning>
                        <div
                          className="sampling-locations-column-spinner-placeholder"
                          aria-hidden
                        />
                      </Spin>
                    </div>
                  ) : wellModes.length === 0 ? (
                    <div className="sampling-locations-empty">
                      <h4>Нет {terminologyLabel.toLowerCase()}</h4>
                      <p>
                        Добавьте первую запись, нажав на кнопку «Добавить{' '}
                        {terminologyLabel.toLowerCase()}».
                      </p>
                    </div>
                  ) : (
                    <div className="sampling-locations-list">
                      {wellModes.map(wellMode => (
                        <div key={wellMode.id} className="sampling-locations-item">
                          <div className="sampling-locations-item-main">
                            <div className="sampling-locations-item-icon">
                              <DashboardOutlined />
                            </div>
                            <div>
                              <div className="sampling-locations-item-name">{wellMode.name}</div>
                            </div>
                          </div>
                          <div className="sampling-locations-item-actions">
                            {canUpdate && (
                              <Button
                                type="text"
                                size="small"
                                icon={<EditOutlined />}
                                onClick={() => modals.handleEditWellMode(wellMode)}
                                className="sampling-locations-edit-button"
                              />
                            )}
                            {canDelete && (
                              <Button
                                type="text"
                                size="small"
                                icon={<DeleteOutlined />}
                                danger
                                onClick={() => modals.handleDeleteWellMode(wellMode)}
                              />
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </section>
              </div>
            </>
          )}
        </div>
      </div>

      <CreateBranchModal
        open={modals.isCreateBranchModalOpen}
        laboratoryId={labId}
        departmentId={deptId}
        showPhone={canShowPhone}
        showNote={canShowNote}
        showCustomerActivityPlace={canShowCustomerActivityPlace}
        onClose={modals.closeCreateBranchModal}
        onSuccess={modals.handleCreateBranchSuccess}
      />

      <EditBranchModal
        open={modals.isEditBranchModalOpen}
        branch={modals.branchForModal}
        showPhone={canShowPhone}
        showNote={canShowNote}
        showCustomerActivityPlace={canShowCustomerActivityPlace}
        onClose={modals.closeEditBranchModal}
        onSuccess={modals.handleEditBranchSuccess}
      />

      <DeleteBranchModal
        open={modals.isDeleteBranchModalOpen}
        branch={modals.branchForModal}
        onClose={modals.closeDeleteBranchModal}
        onSuccess={modals.handleDeleteBranchSuccess}
      />

      <BindBranchTestObjectsModal
        open={modals.isBindTestObjectsModalOpen}
        branch={modals.branchForModal}
        laboratoryId={labId}
        departmentId={deptId}
        onClose={modals.closeBindTestObjectsModal}
        onSuccess={modals.handleBindTestObjectsSuccess}
      />

      {selectedBranch !== null && (
        <CreateSamplingLocationModal
          open={modals.isCreateLocationModalOpen}
          branchId={selectedBranch.id}
          onClose={modals.closeCreateLocationModal}
          onSuccess={modals.handleCreateLocationSuccess}
        />
      )}

      <EditSamplingLocationModal
        open={modals.isEditLocationModalOpen}
        location={modals.selectedLocation}
        onClose={modals.closeEditLocationModal}
        onSuccess={modals.handleEditLocationSuccess}
      />

      <DeleteSamplingLocationModal
        open={modals.isDeleteLocationModalOpen}
        location={modals.selectedLocation}
        onClose={modals.closeDeleteLocationModal}
        onSuccess={modals.handleDeleteLocationSuccess}
      />

      {selectedBranch !== null && (
        <CreateWellModeModal
          open={modals.isCreateWellModeModalOpen}
          branchId={selectedBranch.id}
          onClose={modals.closeCreateWellModeModal}
          onSuccess={modals.handleCreateWellModeSuccess}
        />
      )}

      <EditWellModeModal
        open={modals.isEditWellModeModalOpen}
        wellMode={modals.selectedWellMode}
        onClose={modals.closeEditWellModeModal}
        onSuccess={modals.handleEditWellModeSuccess}
      />

      <DeleteWellModeModal
        open={modals.isDeleteWellModeModalOpen}
        wellMode={modals.selectedWellMode}
        onClose={modals.closeDeleteWellModeModal}
        onSuccess={modals.handleDeleteWellModeSuccess}
      />
    </Layout>
  );
};

export default SamplingLocationsWorkspaceView;

import { lazy, Suspense, type ComponentType } from 'react';
import { Modal } from '@/shared/ui/Modal';
import { Spin } from '@/shared/ui/Spin';
import type { FillCalculationsModalProps } from './ui/FillCalculationsModal';
import './ui/FillCalculationsModal.css';

const LazyFillCalculationsModal = lazy(async () => {
  try {
    return await import('./ui/FillCalculationsModal');
  } catch (error) {
    // После деплоя старый hash chunk 404 — один reload (общий guard с AppErrorBoundary).
    const key = 'laborant_chunk_reload_at';
    const lastReload = Number(sessionStorage.getItem(key) ?? '0');
    if (Date.now() - lastReload >= 10_000) {
      sessionStorage.setItem(key, String(Date.now()));
      window.location.reload();
      return await new Promise<never>(() => undefined);
    }
    throw error;
  }
});

const FillCalculationsModalFallback = ({ onClose, sample }: FillCalculationsModalProps) => (
  <Modal
    header={`Расчёты для пробы ${sample.registration_number}`}
    onClose={onClose}
    onCancel={onClose}
    showEditButton={false}
    editable={false}
    modalWidth="1800"
  >
    <div className="fill-calculations-modal-content fill-calculations-modal-content--loading">
      <Spin size="large" />
    </div>
  </Modal>
);

export const FillCalculationsModal: ComponentType<FillCalculationsModalProps> = props => (
  <Suspense fallback={<FillCalculationsModalFallback {...props} />}>
    <LazyFillCalculationsModal {...props} />
  </Suspense>
);

type MethodFormCardDeleteButtonProps = {
  label: string;
  onClick: () => void;
};

/** Кнопка удаления карточки в заголовке сворачиваемой панели. */
export function MethodFormCardDeleteButton({ label, onClick }: MethodFormCardDeleteButtonProps) {
  return (
    <button
      type="button"
      className="method-form-card-delete"
      aria-label={label}
      onClick={event => {
        event.stopPropagation();
        onClick();
      }}
    >
      ×
    </button>
  );
}

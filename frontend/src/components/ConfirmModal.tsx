import { X } from 'lucide-react';
import './ConfirmModal.css';

type ConfirmModalProps = {
  title: string;
  message: string;
  confirmLabel: string;
  cancelLabel: string;
  onConfirm: () => void;
  onCancel: () => void;
};

export default function ConfirmModal({
  title,
  message,
  confirmLabel,
  cancelLabel,
  onConfirm,
  onCancel,
}: ConfirmModalProps) {
  return (
    <div className="confirm-modal-overlay" role="dialog" aria-modal="true" aria-labelledby="confirm-modal-title">
      <div className="confirm-modal-card">
        <button type="button" className="confirm-modal-close" onClick={onCancel} aria-label="Close dialog">
          <X size={22} />
        </button>

        <h3 id="confirm-modal-title">{title}</h3>
        <p>{message}</p>

        <div className="confirm-modal-actions">
          <button type="button" className="confirm-modal-secondary" onClick={onCancel}>
            {cancelLabel}
          </button>
          <button type="button" className="confirm-modal-primary" onClick={onConfirm}>
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}

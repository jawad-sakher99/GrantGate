import { Button } from "./Button.jsx";
import { Dialog } from "./Dialog.jsx";

export function ConfirmDialog({
  open,
  title,
  confirmLabel,
  danger,
  onConfirm,
  onCancel,
  children,
}) {
  return (
    <Dialog open={open} onClose={onCancel} title={title}>
      <div className="stack">{children}</div>
      <div className="dialog__actions">
        <Button onClick={onCancel}>Cancel</Button>
        <Button variant={danger ? "danger" : "primary"} onClick={onConfirm}>
          {confirmLabel}
        </Button>
      </div>
    </Dialog>
  );
}

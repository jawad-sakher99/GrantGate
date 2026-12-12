import { X } from "lucide-react";
import { useEffect, useId, useRef } from "react";

import { Button } from "./Button.jsx";

// A native modal dialog: focus is trapped and Escape closes it. Nothing is rendered while closed.
export function Dialog({ open, onClose, title, side, children }) {
  const ref = useRef(null);
  const titleId = useId();
  useEffect(() => {
    const dialog = ref.current;
    if (open && dialog && !dialog.open) dialog.showModal();
  }, [open]);
  if (!open) return null;
  return (
    <dialog
      ref={ref}
      className={`dialog${side ? " dialog--side" : ""}`}
      aria-labelledby={titleId}
      onClose={onClose}
      onCancel={onClose}
    >
      <div className="dialog__inner">
        <div className="dialog__head">
          <h2 className="card__title" id={titleId}>
            {title}
          </h2>
          <Button variant="ghost" size="small" icon={X} onClick={onClose}>
            Close
          </Button>
        </div>
        {children}
      </div>
    </dialog>
  );
}

import { AlertTriangle, CheckCircle2, Info, XCircle } from "lucide-react";

const ICONS = { info: Info, warn: AlertTriangle, danger: XCircle, success: CheckCircle2 };

// tone "danger" is announced at once; the rest are read in order.
export function Banner({ tone = "info", title, children }) {
  const Icon = ICONS[tone];
  return (
    <div className={`banner banner--${tone}`} role={tone === "danger" ? "alert" : undefined}>
      <Icon size={20} aria-hidden="true" />
      <div className="banner__body">
        {title && <span className="banner__title">{title}</span>}
        {children}
      </div>
    </div>
  );
}

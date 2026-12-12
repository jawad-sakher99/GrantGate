import { ChevronRight } from "lucide-react";
import { Link } from "react-router";

// crumbs: [{ label, to? }]; the last one is the current page.
export function PageHeader({ title, subtitle, crumbs = [], actions }) {
  return (
    <header className="page-header">
      <div>
        {crumbs.length > 0 && (
          <nav className="crumbs" aria-label="Breadcrumb">
            {crumbs.map((crumb, index) => (
              <span className="row" key={crumb.label}>
                {index > 0 && <ChevronRight size={14} aria-hidden="true" />}
                {crumb.to ? (
                  <Link to={crumb.to}>{crumb.label}</Link>
                ) : (
                  <span aria-current="page">{crumb.label}</span>
                )}
              </span>
            ))}
          </nav>
        )}
        <h1>{title}</h1>
        {subtitle && <p className="page-header__sub">{subtitle}</p>}
      </div>
      {actions && <div className="page-header__actions">{actions}</div>}
    </header>
  );
}

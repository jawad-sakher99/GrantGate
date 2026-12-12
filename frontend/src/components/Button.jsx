import { Link } from "react-router";

const classes = (variant, size) => `btn btn--${variant}${size === "small" ? " btn--small" : ""}`;

export function Button({
  variant = "secondary",
  size,
  icon: Icon,
  children,
  type = "button",
  ...rest
}) {
  return (
    <button type={type} className={classes(variant, size)} {...rest}>
      {Icon && <Icon size={16} aria-hidden="true" />}
      {children}
    </button>
  );
}

export function ButtonLink({ variant = "secondary", size, icon: Icon, children, ...rest }) {
  return (
    <Link className={classes(variant, size)} {...rest}>
      {Icon && <Icon size={16} aria-hidden="true" />}
      {children}
    </Link>
  );
}

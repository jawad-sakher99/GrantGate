export function Card({ title, actions, flush, as: Tag = "section", children, ...rest }) {
  return (
    <Tag className={`card${flush ? " card--flush" : ""}`} {...rest}>
      {(title || actions) && (
        <div className="card__head">
          {title && <h2 className="card__title">{title}</h2>}
          {actions}
        </div>
      )}
      {children}
    </Tag>
  );
}

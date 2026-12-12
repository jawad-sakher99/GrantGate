import { Children, cloneElement, useId } from "react";

// Wires a visible label, hint and error to a single input child.
export function FormField({ label, hint, error, children }) {
  const id = useId();
  const described = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(" ");
  const input = cloneElement(Children.only(children), {
    id,
    "aria-describedby": described || undefined,
    "aria-invalid": error ? "true" : undefined,
  });
  return (
    <div className="field">
      <label className="field__label" htmlFor={id}>
        {label}
      </label>
      {input}
      {hint && (
        <span className="field__hint" id={`${id}-hint`}>
          {hint}
        </span>
      )}
      {error && (
        <span className="field__error" id={`${id}-error`}>
          {error}
        </span>
      )}
    </div>
  );
}

// A 1 to 10 segmented control. Each number is a real radio button, so the arrow keys work.
export function ScoreInput({ name, label, value, disabled, error }) {
  return (
    <fieldset className="field">
      <legend className="field__label">{label}</legend>
      <div className="segmented">
        {Array.from({ length: 10 }, (_, i) => i + 1).map((n) => (
          <label className="segmented__item" key={n}>
            <input
              type="radio"
              name={name}
              value={n}
              defaultChecked={value === n}
              disabled={disabled}
            />
            <span>{n}</span>
          </label>
        ))}
      </div>
      {error && <span className="field__error">{error}</span>}
    </fieldset>
  );
}

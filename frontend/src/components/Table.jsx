export function Table({ caption, hideCaption, scroll, children }) {
  return (
    <div className={`table-wrap${scroll ? " table-wrap--scroll" : ""}`}>
      <table className="table">
        {caption && <caption className={hideCaption ? "sr-only" : undefined}>{caption}</caption>}
        {children}
      </table>
    </div>
  );
}

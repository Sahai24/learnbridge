// Structured surface panel used across signed-in pages.
// Unifies page width and spacing scale, replacing ad-hoc inline styles.
export default function Panel({ title, aside, kicker, className = "", id, children }) {
  return (
    <section id={id} className={`panel ${className}`}>
      {(title || aside || kicker) && (
        <header className="panel-head">
          <div className="panel-head-titles">
            {kicker && <div className="panel-kicker">{kicker}</div>}
            {title && <h2>{title}</h2>}
          </div>
          {aside && <div className="panel-aside">{aside}</div>}
        </header>
      )}
      <div className="panel-body">{children}</div>
    </section>
  );
}

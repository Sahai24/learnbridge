// Standard page header for signed-in pages:
// small context line (kicker), single h1, short sentence (lede), and action buttons.
export default function PageHead({ kicker, title, lede, actions, className = "" }) {
  return (
    <header className={`page-head ${className}`}>
      <div className="page-head-copy">
        {kicker && <div className="page-head-kicker">{kicker}</div>}
        <h1>{title}</h1>
        {lede && <p className="page-head-lede">{lede}</p>}
      </div>
      {actions && <div className="page-head-actions">{actions}</div>}
    </header>
  );
}

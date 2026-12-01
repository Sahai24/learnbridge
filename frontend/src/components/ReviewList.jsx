// Summary list with accessible Edit links to jump back to any previous step.
export default function ReviewList({ items = [] }) {
  return (
    <dl className="review-list" aria-label="Review summary">
      {items.map((item, index) => (
        <div key={index} className="review-list-row">
          <dt className="review-list-term">{item.label}</dt>
          <dd className="review-list-desc">
            <span className="review-list-value">{item.value}</span>
            {item.onEdit && (
              <button
                type="button"
                className="linklike small review-edit-btn"
                onClick={item.onEdit}
                aria-label={`Edit ${item.label}`}
              >
                {item.editLabel || "Edit"}
              </button>
            )}
          </dd>
        </div>
      ))}
    </dl>
  );
}

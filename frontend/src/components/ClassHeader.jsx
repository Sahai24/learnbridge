import { Link, NavLink } from "react-router-dom";

export default function ClassHeader({ classInfo, currentPage }) {
  if (!classInfo) return null;
  const isOverview = currentPage === "Overview";

  return (
    <div className="class-header no-print">
      <nav aria-label="Breadcrumb" className="breadcrumbs">
        <ol>
          <li>
            <Link to="/teacher">My classes</Link>
          </li>
          <li aria-hidden="true" className="crumb-sep">›</li>
          <li>
            {isOverview ? (
              <span aria-current="page" className="current-page">{classInfo.name}</span>
            ) : (
              <Link to={`/teacher/class/${classInfo.code}`}>{classInfo.name}</Link>
            )}
          </li>
          {!isOverview && currentPage && (
            <>
              <li aria-hidden="true" className="crumb-sep">›</li>
              <li>
                <span aria-current="page" className="current-page">{currentPage}</span>
              </li>
            </>
          )}
        </ol>
      </nav>

      <nav aria-label="Class navigation" className="class-tabs">
        <NavLink to={`/teacher/class/${classInfo.code}`} end className="class-tab">
          Overview
        </NavLink>
        <NavLink to={`/teacher/class/${classInfo.code}/books`} className="class-tab">
          Books and tests
        </NavLink>
        <NavLink to={`/teacher/class/${classInfo.code}/report`} className="class-tab">
          Class report
        </NavLink>
      </nav>
    </div>
  );
}

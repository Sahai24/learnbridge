# Frontend Conventions & Behavioral Guardrails

## 1. Role-Aware Navigation
- Never infer user roles or authentication status from the URL pathname alone (e.g., being on `/learn` does not mean a learner is signed in, and being on `/teacher/login` or `/manage` does not mean a teacher or admin is signed in).
- Always verify authentication against the session object:
  - Student navigation (`My dashboard`, `Practice`, `Switch student`) requires `session.learner`.
  - Teacher navigation (`My classes`, `Feedback`, `Log out`) requires `session.user`.
  - Admin navigation (`Administration`) requires `session.user.is_admin`.
- When the current path does not match the signed-in role or the user is signed out, fall back gracefully to the signed-out menu or the menu matching the authenticated user.
- User action failures (e.g., switching student) must display inline user-facing error messages (`role="alert"`), never fail silently.

## 2. Data Fetching and Error Handling Contracts
- Hooks like `useFetch(url)` must handle `null` or empty URLs defensively: skip issuing network requests, skip setting intervals, and set `loading: false`.
- When exposing reload/retry capabilities:
  - Custom hooks must return a reload callback.
  - Callers must destructure `reload` before passing it to error/retry handlers.
  - Error display components (e.g., `ErrorNote`) must implement `onRetry` and render an actionable retry button when provided.

## 3. JSX and CSS Class Consistency
- Verify that JSX markup applies exact class names expected by stylesheet rules (e.g., `.class-tab`, `.crumb-sep`), especially when migrating or extracting shared components.

import React from "react";

export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error, errorInfo) {
    // Silently log in development, no stack traces leaked in UI
    if (typeof console !== "undefined" && console.error) {
      console.error("ErrorBoundary caught:", error, errorInfo);
    }
  }

  componentDidUpdate(prevProps) {
    if (this.state.hasError && prevProps.resetKey !== this.props.resetKey) {
      this.setState({ hasError: false });
    }
  }

  handleReset = () => {
    this.setState({ hasError: false });
    if (this.props.onReset) {
      this.props.onReset();
    }
  };

  handleGoHome = (e) => {
    e.preventDefault();
    this.setState({ hasError: false });
    window.location.href = "/";
  };

  render() {
    if (this.state.hasError) {
      return (
        <main className="page narrow" role="alert" style={{ textAlign: "center", padding: "3rem 1rem" }}>
          <h1>Something went wrong</h1>
          <p style={{ color: "var(--ink-mid)", margin: "1rem 0 2rem" }}>
            An unexpected error occurred while loading this view. You can try again or return home.
          </p>
          <div className="btn-row" style={{ justifyContent: "center", gap: "1rem" }}>
            <button className="btn" type="button" onClick={this.handleReset}>
              Try again
            </button>
            <a className="btn outline" href="/" onClick={this.handleGoHome}>
              Go home
            </a>
          </div>
        </main>
      );
    }
    return this.props.children;
  }
}

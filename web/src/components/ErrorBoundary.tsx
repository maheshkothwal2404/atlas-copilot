import { Component, type ErrorInfo, type ReactNode } from "react";

type ErrorBoundaryProps = {
  children: ReactNode;
};

type ErrorBoundaryState = {
  hasError: boolean;
};

export default class ErrorBoundary extends Component<
  ErrorBoundaryProps,
  ErrorBoundaryState
> {
  state: ErrorBoundaryState = { hasError: false };

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("The application UI failed to render.", error, info);
  }

  render() {
    if (this.state.hasError) {
      return (
        <main role="alert" className="m-6 rounded bg-red-100 p-4 text-red-800">
          Atlas Copilot could not render this view. Reload the page to try again.
        </main>
      );
    }

    return this.props.children;
  }
}

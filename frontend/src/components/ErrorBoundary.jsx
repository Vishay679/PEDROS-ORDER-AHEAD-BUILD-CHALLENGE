import { Component } from 'react'

// Last line of defence: if any screen crashes while drawing, show a short
// message with a way out instead of a blank white page.
// (React only supports this as a class component.)
export default class ErrorBoundary extends Component {
  state = { crashed: false }

  static getDerivedStateFromError() {
    return { crashed: true }
  }

  componentDidCatch(error) {
    console.error('Screen crashed:', error)
  }

  render() {
    if (!this.state.crashed) return this.props.children

    return (
      <main className="page narrow">
        <h1>Something went wrong</h1>
        <p>Sorry, this page couldn't load. Your orders are safe.</p>
        <button className="button" onClick={() => window.location.assign('/')}>
          Back to the start
        </button>
      </main>
    )
  }
}

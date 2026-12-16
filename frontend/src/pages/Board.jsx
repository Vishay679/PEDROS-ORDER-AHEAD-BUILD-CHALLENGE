import { useParams } from 'react-router-dom'

import { api } from '../api.js'
import { usePolling } from '../hooks/usePolling.js'

// For a TV at the counter. Public, so it only shows order numbers.
export default function Board() {
  const { storeId } = useParams()
  const { data: board, error } = usePolling(() => api(`/stores/${storeId}/board`), 5000)

  if (!board) {
    return <main className="board"><p>{error ? error.message : 'Loading…'}</p></main>
  }

  return (
    <main className="board">
      <h1>Pedros {board.store_name}</h1>
      <div className="board-columns">
        <section>
          <h2>Preparing</h2>
          <div className="board-numbers">
            {board.preparing.map((number) => <span key={number}>{number}</span>)}
          </div>
        </section>
        <section className="board-ready">
          <h2>Ready to collect</h2>
          <div className="board-numbers">
            {board.ready.map((number) => <span key={number}>{number}</span>)}
          </div>
        </section>
      </div>
    </main>
  )
}

import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Route, Routes } from 'react-router-dom'

import './index.css'
import Home from './pages/Home.jsx'
import StoreMenu from './pages/StoreMenu.jsx'
import TrackOrder from './pages/TrackOrder.jsx'
import Kitchen from './pages/Kitchen.jsx'
import Manager from './pages/Manager.jsx'
import Board from './pages/Board.jsx'
import NotFound from './pages/NotFound.jsx'
import ErrorBoundary from './components/ErrorBoundary.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    {/* Shows "Something went wrong" instead of a blank page if a screen crashes */}
    <ErrorBoundary>
      <BrowserRouter>
        <Routes>
          {/* Thandi (customer) */}
          <Route path="/" element={<Home />} />
          <Route path="/store/:storeId" element={<StoreMenu />} />
          <Route path="/order/:token" element={<TrackOrder />} />

          {/* Staff screens: every URL names its store */}
          <Route path="/kitchen/:storeId" element={<Kitchen />} />
          <Route path="/manager/:storeId" element={<Manager />} />
          <Route path="/board/:storeId" element={<Board />} />

          <Route path="*" element={<NotFound />} />
        </Routes>
      </BrowserRouter>
    </ErrorBoundary>
  </StrictMode>,
)

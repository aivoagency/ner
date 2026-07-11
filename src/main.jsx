import React from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import App from './App.jsx'
import VoicePage from './VoicePage.jsx'
import BackgroundRemovePage from './BackgroundRemovePage.jsx'
import CVRatePage from './CVRatePage.jsx'
import SalesPredictPage from './SalesPredictPage.jsx'
import SalesAnalyticsPage from './SalesAnalyticsPage.jsx'
import './App.css'

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<App />} />
        <Route path="/voice" element={<VoicePage />} />
        <Route path="/remove-bg" element={<BackgroundRemovePage />} />
        <Route path="/cv-rate" element={<CVRatePage />} />
        <Route path="/sales-predict" element={<SalesPredictPage />} />
        <Route path="/sales-analytics" element={<SalesAnalyticsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  </React.StrictMode>,
)

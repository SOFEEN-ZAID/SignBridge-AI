
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import './index.css'

import App from './App.jsx'
import DemoApp from './DemoApp.jsx'

const isDemo =
  import.meta.env.VITE_DEMO_MODE === 'true'

createRoot(document.getElementById('root')).render(

  <StrictMode>

    {isDemo ? <DemoApp/> : <App/>}

  </StrictMode>

)

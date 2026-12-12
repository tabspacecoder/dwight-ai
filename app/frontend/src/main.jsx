import '@fontsource/inter/400.css'
import '@fontsource/inter/500.css'
import '@fontsource/inter/600.css'
import '@fontsource/ibm-plex-mono/400.css'
import '@fontsource/bangers/400.css'
import '@fontsource/comic-neue/700.css'
import './styles/tokens.css'
import './styles/comic.css'
import './styles/motion.css'

import { createRoot } from 'react-dom/client'
import { Analytics } from '@vercel/analytics/react'
import App from './App.jsx'

createRoot(document.getElementById('root')).render(
  <>
    <App />
    <Analytics />
  </>,
)

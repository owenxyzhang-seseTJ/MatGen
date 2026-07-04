/**
 * MatGen — React Entry Point
 *
 * Mounts the app with ThemeProvider (Ant Design + CSS vars) and RouterProvider.
 */
import React from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import { ThemeProvider } from './theme/ThemeProvider';
import './theme/global.css';
import './theme/mg-demo.css';
import './styles/lattice-studio.css';

const container = document.getElementById('root');
if (!container) throw new Error('Root container #root not found');

const root = createRoot(container);

root.render(
  <React.StrictMode>
    <ThemeProvider>
      <App />
    </ThemeProvider>
  </React.StrictMode>,
);

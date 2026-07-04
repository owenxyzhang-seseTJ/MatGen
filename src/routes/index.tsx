/**
 * MatGen — Route Definitions
 *
 * Uses createHashRouter for Electron loadFile compatibility.
 * Routes are lazy-loaded to keep the main bundle lean:
 * only WorkspaceRoute (AppShell) loads eagerly; Settings & Help
 * are split into separate chunks and fetched on first visit.
 */
import React, { useState, useEffect } from 'react';
import { lazy, Suspense } from 'react';
import { createHashRouter, type RouteObject } from 'react-router-dom';
import { Spin } from 'antd';
import WorkspaceRoute from './WorkspaceRoute';
import LoginPage, { isAuthenticated } from '@/components/login/LoginPage';

/* ------------------------------------------------------------------ */
/*  Lazy-loaded routes                                                 */
/* ------------------------------------------------------------------ */
const SettingsRoute = lazy(() => import('./SettingsRoute'));
const HelpRoute     = lazy(() => import('./HelpRoute'));

/* ------------------------------------------------------------------ */
/*  Shared Suspense wrapper                                           */
/* ------------------------------------------------------------------ */
const LoadingFallback: React.FC = () => (
  <div
    style={{
      display: 'flex',
      justifyContent: 'center',
      alignItems: 'center',
      height: '100vh',
      background: 'var(--matgen-color-bg-layout)',
    }}
  >
    <Spin size="large" />
  </div>
);

const Lazy: React.FC<{ readonly children: React.ReactNode }> = ({ children }) => (
  <Suspense fallback={<LoadingFallback />}>{children}</Suspense>
);

/* ------------------------------------------------------------------ */
/*  Auth Gate — shows login or workspace                               */
/* ------------------------------------------------------------------ */
const AuthGate: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [authed, setAuthed] = useState<boolean | null>(null);

  useEffect(() => {
    setAuthed(isAuthenticated());
  }, []);

  if (authed === null) {
    return <LoadingFallback />;
  }

  if (!authed) {
    return <LoginPage onLogin={() => setAuthed(true)} />;
  }

  return <>{children}</>;
};

/* ------------------------------------------------------------------ */
/*  Route table                                                        */
/* ------------------------------------------------------------------ */
export const router = createHashRouter(
  [
    {
      path: '/',
      element: (
        <AuthGate>
          <WorkspaceRoute />
        </AuthGate>
      ),
    },
    {
      path: '/settings',
      element: (
        <AuthGate>
          <Lazy><SettingsRoute /></Lazy>
        </AuthGate>
      ),
    },
    {
      path: '/help',
      element: (
        <AuthGate>
          <Lazy><HelpRoute /></Lazy>
        </AuthGate>
      ),
    },
    { path: '*', element: <AuthGate><WorkspaceRoute /></AuthGate> },
  ] satisfies RouteObject[],
  {
    future: {
      v7_relativeSplatPath: true,
    },
  },
);

export default router;

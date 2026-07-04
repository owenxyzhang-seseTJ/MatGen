/**
 * MatGen — Workspace Route
 *
 * Renders the AppShell (MenuBar + ToolBar + panels + StatusBar).
 * Phase 4+ will inject runtime providers above this route.
 */
import React from 'react';
import AppShell from '@/components/layout/AppShell';

const WorkspaceRoute: React.FC = () => <AppShell />;

export default WorkspaceRoute;

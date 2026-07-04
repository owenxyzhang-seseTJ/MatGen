/**
 * MatGen — Help Route (Placeholder)
 *
 * Phase 9 will replace this with documentation, keyboard shortcuts,
 * and the About MatGen panel.
 */
import React from 'react';
import { Card, Typography } from 'antd';

const HelpRoute: React.FC = () => (
  <div
    style={{
      padding: 24,
      height: '100vh',
      overflow: 'auto',
      background: 'var(--matgen-color-bg-layout)',
    }}
  >
    <Card>
      <Typography.Title level={4}>Help — Coming Soon</Typography.Title>
      <Typography.Paragraph style={{ color: 'var(--matgen-color-text-secondary)' }}>
        Documentation and keyboard shortcuts will be available in a later phase.
      </Typography.Paragraph>
    </Card>
  </div>
);

export default HelpRoute;

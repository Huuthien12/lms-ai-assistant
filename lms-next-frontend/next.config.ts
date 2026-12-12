import type { NextConfig } from 'next';
const config: NextConfig = {
  poweredByHeader: false,
  distDir: process.env.DEEPTUTOR_AGENT_TEST === 'true'
    ? '.next-agent-test'
    : process.env.DEEPTUTOR_DEFENSE_DEMO === 'true' ? '.next-defense' : '.next',
};
export default config;

/// <reference types="vite/client" />

// Window.urania, UraniaAPI, and all frontend event types live in src/types/index.ts
// to avoid duplicate global declarations.
declare module '3dmol' {
  export * as $3Dmol from '3dmol';
}

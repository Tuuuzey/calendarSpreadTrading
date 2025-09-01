/// <reference types="vite/client" />
interface ImportMetaEnv {
  readonly VITE_EARNINGS_API: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
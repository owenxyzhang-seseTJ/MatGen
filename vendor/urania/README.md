# Urania Runtime Bundle

This directory contains the bundled `Urania` runtime assets that keep the public `MatGen` release runnable in local and packaged environments.

## Included assets

- `urania`: packaged executable used by the backend runtime bridge
- `export-html/`: HTML session-export assets required by the runtime bundle
- `assets/` and `photon_rs_bg.wasm`: runtime resources referenced by the packaged executable

## Packaging note

These files are kept as a runtime bundle, not as the editable source of the harness itself. The public authoring surface for this repository lives in the root `MatGen` app, backend, and `urania-extensions/`.

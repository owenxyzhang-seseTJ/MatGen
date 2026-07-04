/**
 * 3dmol Custom Type Declarations
 *
 * The upstream 3dmol package's TypeScript types don't properly
 * export `createViewer`, `GLViewer`, and `GLModel` as module exports.
 * This declaration file fixes the type mismatch.
 */
declare module '3dmol' {
  export interface GLViewer {
    removeAllModels(): void;
    removeAllShapes(): void;
    addModel(): GLModel;
    setClickable(selection: object, enabled: boolean, callback: (atom: { serial?: number; rawIndex?: number }) => void): void;
    resize(): void;
    render(): void;
    setStyle(selection: object, style: object): void;
    setBackgroundColor(color: string, alpha: number): void;
    clear(): void;
    getNumAtoms(): number;
    getModel(): GLModel;
    // Additional methods used in the codebase
    addLine(spec: object): void;
    zoomTo(selection?: object, options?: object): void;
    setPerceivedDistance(distance: number): void;
    rotate(x: number, y: number, z: number): void;
    pngURI(): string;
    spin(enable: boolean): void;
    setSpin(speed: number): void;
  }

  export interface GLModel {
    addAtoms(atoms: object[]): void;
    setStyle(selection: object, style: object): void;
    removeAllShapes(): void;
  }

  export interface $3Dmol {
    createViewer(container: HTMLElement, options: { backgroundColor?: string; antialias?: boolean }): GLViewer;
    GLViewer: GLViewer;
    GLModel: GLModel;
  }

  export const $3Dmol: $3Dmol;
  export default $3Dmol;
}

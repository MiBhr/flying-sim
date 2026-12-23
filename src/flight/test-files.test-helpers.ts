// Test-only file access (Vitest runs in Node; the repository has no Node types, hence the
// untyped import, as in `src/aircraft/<id>/model.test.ts`).

export const AIRCRAFT_IDS = [
  'albatros_b2',
  'b25',
  'bristol_f2b',
  'cessna172',
  'fa50',
  'f35',
  'fokker_d7',
  'fokker_ev_stec',
  'mig29',
  'pzl_los',
] as const;

const fsModule = 'node:fs';

/** Bytes of a file under `public/`, e.g. `models/pzl_los/pzl_los.glb`. */
export async function readPublicFile(path: string): Promise<Uint8Array> {
  const fs = (await import(/* @vite-ignore */ fsModule)) as {
    readFileSync(path: URL): Uint8Array;
  };
  return fs.readFileSync(new URL(`../../public/${path}`, import.meta.url));
}

export function modelPath(id: string): string {
  return `models/${id}/${id}.glb`;
}

export function collidersPath(id: string): string {
  return `models/${id}/${id}_colliders.glb`;
}

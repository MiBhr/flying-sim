import type { Field } from './home.js';

/** A photograph shows the grass runway itself, with its boundary marks; one of concrete is drawn. */
export function runwayDrawn(
  field: Pick<Field, 'airOnly' | 'surface'>,
  photographs: boolean,
): boolean {
  return field.airOnly === undefined && !(photographs && field.surface.kind === 'grass');
}

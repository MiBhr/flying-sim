// How each source of the loads on the aircraft is named and coloured, shared by the telemetry
// table and the force vectors so a row and its arrow match.

/** Display names and colours of the known sources, in table order; engines follow the fuselage. */
const HEAD: readonly (readonly [id: string, label: string, color: string])[] = [
  ['wing', 'Wings', '#42a5f5'],
  ['stab_h', 'Tailplane', '#66bb6a'],
  ['stab_v', 'Fin', '#ffa726'],
  ['body', 'Fuselage', '#ce93d8'],
];
const TAIL: readonly (readonly [id: string, label: string, color: string])[] = [
  ['gear', 'Gear', '#a1887f'],
  ['brake_chute', 'Brake chute', '#ff8a65'],
  ['hull', 'Hull', '#90a4ae'],
  ['obstacle', 'Obstacles', '#8d6e63'],
  ['foliage', 'Foliage', '#9ccc65'],
];
const ENGINE_COLOR = '#ef5350';
export const WEIGHT_STYLE = { label: 'Weight', color: '#fdd835' } as const;
export const TOTAL_STYLE = { label: 'Total', color: '#ffffff' } as const;
export const AIRFLOW_STYLE = { label: 'Airflow', color: '#b2ebf2' } as const;

const ENGINE = /^engine_(\d+)$/;

export function loadLabel(id: string): string {
  const known = [...HEAD, ...TAIL].find(([k]) => k === id)?.[1];
  if (known !== undefined) {
    return known;
  }
  const engine = ENGINE.exec(id);
  return engine === null ? id : `Engine ${engine[1]}`;
}

export function loadColor(id: string): string {
  const known = [...HEAD, ...TAIL].find(([k]) => k === id)?.[2];
  if (known !== undefined) {
    return known;
  }
  return ENGINE.test(id) ? ENGINE_COLOR : '#bdbdbd';
}

/** Sort key: surfaces and fuselage, then engines by number, then gear and hull. */
export function loadRank(id: string): number {
  const head = HEAD.findIndex(([k]) => k === id);
  if (head >= 0) {
    return head;
  }
  const tail = TAIL.findIndex(([k]) => k === id);
  if (tail >= 0) {
    return 200 + tail;
  }
  const engine = ENGINE.exec(id);
  return engine === null ? 300 : 100 + Number(engine[1]);
}

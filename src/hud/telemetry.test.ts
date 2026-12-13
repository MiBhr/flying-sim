import { QUAT_IDENTITY, quatFromAxisAngle } from '@usf/core';
import { describe, expect, it } from 'vitest';
import type { LoadSource } from '../flight/state.js';
import { telemetryRows } from './telemetry.js';

const ZERO = { x: 0, y: 0, z: 0 };
const src = (id: string, f = ZERO, t = ZERO): LoadSource => ({
  id,
  forceBodyN: f,
  torqueBodyNm: t,
});

describe('telemetryRows', () => {
  it('pilot axes: forward = −z, right = +x, up = +y; roll right, pitch up, yaw right positive', () => {
    const rows = telemetryRows(
      [src('wing', { x: 1, y: 2, z: -3 }, { x: 4, y: 5, z: 6 })],
      0,
      QUAT_IDENTITY,
    );
    const wing = rows.find((r) => r.label === 'Wings');
    expect(wing).toEqual({
      label: 'Wings',
      forward: 3,
      right: 1,
      up: 2,
      roll: -6,
      pitch: 4,
      yaw: -5,
    });
  });

  it('labels and order: surfaces, fuselage, engines, gear, hull, then weight and total', () => {
    const rows = telemetryRows(
      [src('gear'), src('engine_1'), src('stab_v'), src('body'), src('stab_h'), src('wing')],
      0,
      QUAT_IDENTITY,
    );
    expect(rows.map((r) => r.label)).toEqual([
      'Wings',
      'Tailplane',
      'Fin',
      'Fuselage',
      'Engine 1',
      'Gear',
      'Weight',
      'Total',
    ]);
  });

  it('weight in body axes (nose up 90°: weight acts aft) and the total includes it', () => {
    const noseUp = quatFromAxisAngle({ x: 1, y: 0, z: 0 }, Math.PI / 2);
    const rows = telemetryRows([src('engine_1', { x: 0, y: 0, z: -3000 })], 9000, noseUp);
    const weight = rows.find((r) => r.label === 'Weight');
    expect(weight?.forward).toBeCloseTo(-9000, 6);
    expect(weight?.up).toBeCloseTo(0, 6);
    expect(weight?.roll).toBe(0);
    const total = rows.find((r) => r.label === 'Total');
    expect(total?.forward).toBeCloseTo(-6000, 6);
  });
});

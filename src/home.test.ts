import { describe, expect, it } from 'vitest';
import { FIELD_LOCATION, HOME_HEADING_DEG, HOME_RUNWAY, HOME_RUNWAY_LENGTH_M } from './home.js';
import { locationToWorld } from './terrain.js';

describe('home runway 29 of Jelenia Góra, as mapped', () => {
  it('about 800 m long, take-off to the west-north-west', () => {
    expect(HOME_RUNWAY_LENGTH_M).toBeGreaterThan(780);
    expect(HOME_RUNWAY_LENGTH_M).toBeLessThan(830);
    // the runway's number is its magnetic heading to 10°; the variation there is about 5° east
    expect(HOME_HEADING_DEG).toBeGreaterThan(285);
    expect(HOME_HEADING_DEG).toBeLessThan(300);
  });

  it('the world’s origin is on the centreline, 30 m in from the end of runway 29', () => {
    const near = locationToWorld(HOME_RUNWAY.end29.latitudeDeg, HOME_RUNWAY.end29.longitudeDeg);
    const far = locationToWorld(HOME_RUNWAY.end11.latitudeDeg, HOME_RUNWAY.end11.longitudeDeg);
    expect(Math.hypot(near.x, near.z)).toBeCloseTo(30, 0);
    const length = Math.hypot(far.x - near.x, far.z - near.z);
    expect(length / HOME_RUNWAY_LENGTH_M).toBeCloseTo(1, 2);
    // the origin's distance from the line between the ends
    expect(Math.abs(near.x * far.z - near.z * far.x) / length).toBeLessThan(0.05);
    // and the heading points along it
    const h = (HOME_HEADING_DEG * Math.PI) / 180;
    expect(far.x * Math.cos(h) + far.z * Math.sin(h)).toBeLessThan(2);
    expect(far.x * Math.sin(h) - far.z * Math.cos(h)).toBeGreaterThan(740);
    expect(FIELD_LOCATION.altitudeM).toBe(341);
  });
});

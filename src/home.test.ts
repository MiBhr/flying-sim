import { describe, expect, it } from 'vitest';
import { AIRCRAFT } from './aircraft-select.js';
import { FIELD, FIELD_LOCATION, FIELDS, fieldOf, HOME_HEADING_DEG, usualStart } from './home.js';
import { locationToWorld } from './terrain.js';

describe('home runway 29 of Jelenia Góra, as mapped', () => {
  const jg = FIELDS.jelenia_gora;

  it('about 800 m long, take-off to the west-north-west', () => {
    expect(jg.runwayLengthM).toBeGreaterThan(780);
    expect(jg.runwayLengthM).toBeLessThan(830);
    // the runway's number is its magnetic heading to 10°; the variation there is about 5° east
    expect(jg.headingDeg).toBeGreaterThan(285);
    expect(jg.headingDeg).toBeLessThan(300);
  });

  it('the world’s origin is on the centreline, 30 m in from the end of runway 29', () => {
    const near = locationToWorld(jg.runway.start.latitudeDeg, jg.runway.start.longitudeDeg);
    const far = locationToWorld(jg.runway.far.latitudeDeg, jg.runway.far.longitudeDeg);
    expect(Math.hypot(near.x, near.z)).toBeCloseTo(30, 0);
    const length = Math.hypot(far.x - near.x, far.z - near.z);
    expect(length / jg.runwayLengthM).toBeCloseTo(1, 2);
    // the origin's distance from the line between the ends
    expect(Math.abs(near.x * far.z - near.z * far.x) / length).toBeLessThan(0.05);
    // and the heading points along it
    const h = (HOME_HEADING_DEG * Math.PI) / 180;
    expect(far.x * Math.cos(h) + far.z * Math.sin(h)).toBeLessThan(2);
    expect(far.x * Math.sin(h) - far.z * Math.cos(h)).toBeGreaterThan(740);
    expect(FIELD_LOCATION.altitudeM).toBe(341);
  });
});

describe('Liberec (LKLB), runway 34 as mapped', () => {
  const lb = FIELDS.liberec;

  it('about 900 m of the 1020 m strip, take-off to the north-north-west', () => {
    expect(lb.runwayLengthM).toBeGreaterThan(870);
    expect(lb.runwayLengthM).toBeLessThan(920);
    // runway 34: magnetic 340°, the variation there is about 5° east
    expect(lb.headingDeg).toBeGreaterThan(330);
    expect(lb.headingDeg).toBeLessThan(340);
    expect(lb.location.altitudeM).toBe(405);
  });

  it('starts 30 m in from the south-east end, on the centreline', () => {
    const { start, far } = lb.runway;
    const t = 30 / lb.runwayLengthM;
    expect(lb.location.latitudeDeg).toBeCloseTo(
      start.latitudeDeg + t * (far.latitudeDeg - start.latitudeDeg),
      9,
    );
    expect(lb.location.longitudeDeg).toBeCloseTo(
      start.longitudeDeg + t * (far.longitudeDeg - start.longitudeDeg),
      9,
    );
  });
});

describe('Malbork (EPMB), runway 26 as mapped', () => {
  it('about 2750 m of concrete, take-off to the west', () => {
    const mb = FIELDS.malbork;
    expect(mb.runwayLengthM).toBeGreaterThan(2700);
    expect(mb.runwayLengthM).toBeLessThan(2800);
    // runway 26: magnetic 260° to 10°, the variation there is about 6° east
    expect(mb.headingDeg).toBeGreaterThan(255);
    expect(mb.headingDeg).toBeLessThan(270);
    expect(mb.location.altitudeM).toBe(6);
  });
});

describe('field of an aircraft', () => {
  it('the Albatros starts from Liberec, the jets from Malbork, the others from Jelenia Góra', () => {
    expect(fieldOf('albatros_b2')).toBe('liberec');
    expect(fieldOf('fa50')).toBe('malbork');
    expect(fieldOf('f35')).toBe('malbork');
    expect(fieldOf('mig29')).toBe('malbork');
    expect(fieldOf('b25')).toBe('malbork');
    for (const a of AIRCRAFT.filter(
      (x) =>
        x.id !== 'albatros_b2' &&
        x.id !== 'fa50' &&
        x.id !== 'f35' &&
        x.id !== 'mig29' &&
        x.id !== 'b25' &&
        x.id !== 'cessna172',
    )) {
      expect(fieldOf(a.id)).toBe('jelenia_gora');
    }
  });

  it('only the B-25 starts in the air over its field by default, 800 m above the ground', () => {
    expect(usualStart('b25')).toEqual({ kind: 'air', heightAboveGroundM: 800 });
    for (const a of AIRCRAFT.filter((x) => x.id !== 'b25')) {
      expect(usualStart(a.id)).toEqual({ kind: 'ground' });
    }
  });

  it('a page without an address flies from Jelenia Góra', () => {
    expect(FIELD.id).toBe('jelenia_gora');
  });
});

describe('Bogatynia, the Cessna 172’s airborne start', () => {
  const bo = FIELDS.bogatynia;

  it('is where the Cessna starts, with no runway to draw, heading east-south-east', () => {
    expect(fieldOf('cessna172')).toBe('bogatynia');
    expect(bo.airOnly?.heightAboveGroundM).toBe(750);
    expect(bo.headingDeg).toBeGreaterThan(95);
    expect(bo.headingDeg).toBeLessThan(105);
    expect(bo.location.latitudeDeg).toBeCloseTo(50.9, 2);
    expect(bo.location.longitudeDeg).toBeCloseTo(14.95, 2);
  });

  it('the other fields keep their runways', () => {
    expect(FIELDS.jelenia_gora.airOnly).toBeUndefined();
    expect(FIELDS.malbork.airOnly).toBeUndefined();
  });
});

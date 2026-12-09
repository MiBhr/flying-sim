// International Standard Atmosphere (U.S. Standard Atmosphere 1976), troposphere and the
// isothermal layer to 20 km. Altitude is geometric metres above sea level, clamped to
// [−1000, 20 000] m (the troposphere law continues below sea level). Calm air (spec §6.6).

export interface Air {
  readonly temperatureK: number;
  readonly pressurePa: number;
  readonly densityKgM3: number;
  readonly speedOfSoundMs: number;
}

const T0 = 288.15; // K
const P0 = 101_325; // Pa
const LAPSE = -0.0065; // K/m
const H_TROPOPAUSE = 11_000; // m
const H_MIN = -1000; // m
const H_MAX = 20_000; // m
const G0 = 9.80665; // m/s²
const R_AIR = 287.05287; // J/(kg·K)
const GAMMA = 1.4;

const T_TROPOPAUSE = T0 + LAPSE * H_TROPOPAUSE;
const P_TROPOPAUSE = P0 * (T_TROPOPAUSE / T0) ** (-G0 / (LAPSE * R_AIR));

export function isa(altitudeM: number): Air {
  const h = Math.min(H_MAX, Math.max(H_MIN, altitudeM));
  let temperatureK: number;
  let pressurePa: number;
  if (h <= H_TROPOPAUSE) {
    temperatureK = T0 + LAPSE * h;
    pressurePa = P0 * (temperatureK / T0) ** (-G0 / (LAPSE * R_AIR));
  } else {
    temperatureK = T_TROPOPAUSE;
    pressurePa = P_TROPOPAUSE * Math.exp((-G0 * (h - H_TROPOPAUSE)) / (R_AIR * T_TROPOPAUSE));
  }
  return {
    temperatureK,
    pressurePa,
    densityKgM3: pressurePa / (R_AIR * temperatureK),
    speedOfSoundMs: Math.sqrt(GAMMA * R_AIR * temperatureK),
  };
}

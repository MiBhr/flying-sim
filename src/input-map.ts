import type { InputMap } from '@usf/input';

/** Flight controls (spec §7.7) and the cameras. No control is bound to two actions. */
export const INPUT_MAP: InputMap = {
  version: 1,
  actions: {
    // stick (gamepad): pitch +1 nose up (stick back), roll +1 right wing down
    pitch: { type: 'axis', bindings: [{ control: 'gamepad0/axis1', deadzone: 0.1 }] },
    roll: { type: 'axis', bindings: [{ control: 'gamepad0/axis0', deadzone: 0.1 }] },
    // stick keys move the stick at a rate and leave it there; Space centres it
    pitchKeys: {
      type: 'axis',
      bindings: [{ negative: 'keyboard/KeyW', positive: 'keyboard/KeyS' }],
    },
    rollKeys: {
      type: 'axis',
      bindings: [{ negative: 'keyboard/KeyA', positive: 'keyboard/KeyD' }],
    },
    stickCenter: { type: 'button', bindings: [{ control: 'keyboard/Space' }] },
    // pedals (gamepad): +1 nose right
    yaw: { type: 'axis', bindings: [{ control: 'gamepad0/axis2', deadzone: 0.15 }] },
    // pedal keys E / Q move the pedals at a rate and leave them there; F centres them
    yawKeys: {
      type: 'axis',
      bindings: [{ negative: 'keyboard/KeyQ', positive: 'keyboard/KeyE' }],
    },
    pedalsCenter: { type: 'button', bindings: [{ control: 'keyboard/KeyF' }] },
    // throttle lever: ArrowUp / ArrowDown move it (rate); right stick up on the gamepad
    throttle: {
      type: 'axis',
      bindings: [
        { negative: 'keyboard/ArrowDown', positive: 'keyboard/ArrowUp' },
        { control: 'gamepad0/axis3', deadzone: 0.15, invert: true },
      ],
    },
    // rpm lever (constant-speed propellers): ArrowRight / ArrowLeft
    rpm: {
      type: 'axis',
      bindings: [{ negative: 'keyboard/ArrowLeft', positive: 'keyboard/ArrowRight' }],
    },
    // hold N to crank the engines; O stops them; M toggles the magnetos
    engineStart: { type: 'button', bindings: [{ control: 'keyboard/KeyN' }] },
    engineStop: { type: 'button', bindings: [{ control: 'keyboard/KeyO' }] },
    magnetos: { type: 'button', bindings: [{ control: 'keyboard/KeyM' }] },
    // flaps one notch: X down, Z up
    flapsDown: { type: 'button', bindings: [{ control: 'keyboard/KeyX' }] },
    flapsUp: { type: 'button', bindings: [{ control: 'keyboard/KeyZ' }] },
    // trim (aircraft with a trim device): . nose up, , nose down
    trim: {
      type: 'axis',
      bindings: [{ negative: 'keyboard/Comma', positive: 'keyboard/Period' }],
    },
    // aileron and rudder trim (aircraft that have them): 8 right wing down, 7 left; 0 nose right, 9 left
    trimRoll: {
      type: 'axis',
      bindings: [{ negative: 'keyboard/Digit7', positive: 'keyboard/Digit8' }],
    },
    trimYaw: {
      type: 'axis',
      bindings: [{ negative: 'keyboard/Digit9', positive: 'keyboard/Digit0' }],
    },
    // cut an engine and feather its propeller, or let it out of feather (aircraft that can)
    featherLeft: { type: 'button', bindings: [{ control: 'keyboard/Digit1' }] },
    featherRight: { type: 'button', bindings: [{ control: 'keyboard/Digit2' }] },
    brakes: {
      type: 'button',
      bindings: [{ control: 'keyboard/KeyB' }, { control: 'gamepad0/button6' }],
    },
    gear: { type: 'button', bindings: [{ control: 'keyboard/KeyG' }] },
    // airbrakes out / in (aircraft that have them)
    airbrake: { type: 'button', bindings: [{ control: 'keyboard/KeyT' }] },
    brakeChute: { type: 'button', bindings: [{ control: 'keyboard/KeyP' }] },
    reset: { type: 'button', bindings: [{ control: 'keyboard/KeyR' }] },
    cameraNext: { type: 'button', bindings: [{ control: 'keyboard/KeyC' }] },
    // free and cockpit camera look: L / J (yaw), I / K (pitch); mouse drag with the primary button
    lookX: { type: 'axis', bindings: [{ negative: 'keyboard/KeyJ', positive: 'keyboard/KeyL' }] },
    lookY: { type: 'axis', bindings: [{ negative: 'keyboard/KeyK', positive: 'keyboard/KeyI' }] },
    dragX: { type: 'axis', bindings: [{ control: 'mouse/deltaX' }] },
    dragY: { type: 'axis', bindings: [{ control: 'mouse/deltaY' }] },
    dragHold: { type: 'button', bindings: [{ control: 'mouse/button0' }] },
    // cockpit camera: look straight ahead again (H: head)
    lookCenter: { type: 'button', bindings: [{ control: 'keyboard/KeyH' }] },
    // force and moment vectors on the aircraft, on / off
    vectors: { type: 'button', bindings: [{ control: 'keyboard/KeyV' }] },
    // cockpit camera: seat up (PgUp) / down (PgDn)
    seatHeight: {
      type: 'axis',
      bindings: [{ negative: 'keyboard/PageDown', positive: 'keyboard/PageUp' }],
    },
    // orbit camera: [ / ] turn, ' / \ tilt, - / = zoom; mouse drag and wheel
    orbitX: {
      type: 'axis',
      bindings: [{ negative: 'keyboard/BracketLeft', positive: 'keyboard/BracketRight' }],
    },
    orbitY: {
      type: 'axis',
      bindings: [{ negative: 'keyboard/Quote', positive: 'keyboard/Backslash' }],
    },
    orbitZoom: {
      type: 'axis',
      bindings: [{ negative: 'keyboard/Equal', positive: 'keyboard/Minus' }],
    },
    wheel: { type: 'axis', bindings: [{ control: 'mouse/wheelY' }] },
  },
};

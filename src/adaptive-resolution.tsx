// Keeps the frame rate on high-density screens: with two device pixels per CSS pixel the scene has
// four times the pixels to shade, which an integrated GPU cannot do in time. When frames are slow
// the drawing buffer gets fewer pixels, step by step, never fewer than one per CSS pixel; when
// they are fast again it gets them back. A screen with one device pixel per CSS pixel is never
// changed.

import { useFrame, useThree } from '@react-three/fiber';
import { type ReactNode, useEffect, useRef, useState } from 'react';

/** Frames slower than this, ms, ask for fewer pixels. */
const SLOW_MS = 28;
/** Frames faster than this, ms, allow more. */
const FAST_MS = 18;
/** Length of one measurement, frames. */
const WINDOW = 45;
/** A longer frame is a pause (a hidden tab, a load), not a slow frame, ms. */
const PAUSE_MS = 400;
const STEP = 0.25;
/** Fast measurements in a row before going back up; doubled each time that turned out too much. */
const PATIENCE = 4;

/** Decides the pixel ratio from the frame times. */
export class ResolutionGovernor {
  private readonly times: number[] = [];
  private fast = 0;
  private patience = PATIENCE;
  private wentUp = false;
  ratio: number;

  constructor(
    readonly most: number,
    readonly least = 1,
  ) {
    this.ratio = most;
  }

  /** Takes one frame's time; true when `ratio` has changed. */
  frame(ms: number): boolean {
    if (ms > PAUSE_MS || this.most <= this.least) {
      return false;
    }
    this.times.push(ms);
    if (this.times.length < WINDOW) {
      return false;
    }
    const sorted = this.times.sort((a, b) => a - b);
    const median = sorted[WINDOW >> 1] ?? 0;
    this.times.length = 0;
    if (median > SLOW_MS && this.ratio > this.least) {
      if (this.wentUp) {
        this.patience *= 2;
      }
      this.wentUp = false;
      this.fast = 0;
      this.ratio = Math.max(this.least, this.ratio - STEP);
      return true;
    }
    this.fast = median < FAST_MS ? this.fast + 1 : 0;
    if (this.fast >= this.patience && this.ratio < this.most) {
      this.fast = 0;
      this.wentUp = true;
      this.ratio = Math.min(this.most, this.ratio + STEP);
      return true;
    }
    return false;
  }
}

/** Applies the governor to the view; a child of `SimulationView`. */
export function AdaptiveResolution(): ReactNode {
  const setDpr = useThree((state) => state.setDpr);
  const dpr = useThree((state) => state.viewport.dpr);
  // the screen's own ratio, as the canvas started with
  const [governor] = useState(() => new ResolutionGovernor(dpr));
  const last = useRef(Number.NaN);
  useEffect(() => () => setDpr(governor.most), [setDpr, governor]);
  useFrame(() => {
    const now = performance.now();
    const ms = now - last.current;
    last.current = now;
    if (ms >= 0 && governor.frame(ms)) {
      setDpr(governor.ratio);
    }
  });
  return null;
}

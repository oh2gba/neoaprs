// The sounds of the page's alert, made with the Web Audio API when they play (short soft tones): no
// sound file. A browser lets a page make sound only after a click or key press, so `unlock` is
// called from the first one, and `play` stays silent, and says so, while the audio is still locked.

/** One tone of a sound: pitch in Hz, when it starts and how long it lasts (seconds), and its wave. */
type Tone = readonly [hz: number, at: number, sec: number, wave?: OscillatorType];

/** The sounds NeoAPRS makes itself, in the order of the list: the first is the default. */
export const SOUNDS = {
  chime: [
    [784, 0, 0.45],
    [1047, 0.16, 0.45],
  ],
  bell: [
    [1319, 0, 1.1],
    [2637, 0, 0.5],
  ],
  ping: [[1568, 0, 0.3]],
  drop: [
    [1175, 0, 0.18],
    [880, 0.14, 0.18],
    [659, 0.28, 0.3],
  ],
  rise: [
    [523, 0, 0.18],
    [659, 0.14, 0.18],
    [784, 0.28, 0.3],
  ],
  doorbell: [
    [988, 0, 0.5],
    [784, 0.4, 0.7],
  ],
  pulse: [
    [880, 0, 0.12, "triangle"],
    [880, 0.22, 0.12, "triangle"],
    [880, 0.44, 0.12, "triangle"],
  ],
  beep: [[1000, 0, 0.35, "square"]],
} as const satisfies Record<string, readonly Tone[]>;

export type SoundName = keyof typeof SOUNDS;
export const SOUND_NAMES = Object.keys(SOUNDS) as readonly SoundName[];
export const DEFAULT_SOUND: SoundName = "chime";

/** Whether the text names one of the sounds. */
export const isSoundName = (name: string | null): name is SoundName => name !== null && name in SOUNDS;

const PEAK = 0.18;
const PEAK_SQUARE = 0.06;

interface AudioWindow {
  AudioContext?: typeof AudioContext;
  webkitAudioContext?: typeof AudioContext;
}

export class Chime {
  private context: AudioContext | null = null;

  /** Makes the audio context (inside a click or key press) and lets it run; false if the browser
   * has none or will not run it. */
  async unlock(): Promise<boolean> {
    try {
      if (this.context === null) {
        const w = window as unknown as AudioWindow;
        const Context = w.AudioContext ?? w.webkitAudioContext;
        if (Context === undefined) return false;
        this.context = new Context();
      }
      if (this.context.state !== "running") await this.context.resume();
      return this.context.state === "running";
    } catch {
      return false;
    }
  }

  get unlocked(): boolean {
    return this.context?.state === "running";
  }

  /** Unlocks the audio if it may run and plays the sound; false, and silent, where it may not. */
  async playNow(name: SoundName = DEFAULT_SOUND): Promise<boolean> {
    return (await this.unlock()) && this.play(name);
  }

  /** Plays the sound; false, and silent, while the audio is locked. */
  play(name: SoundName = DEFAULT_SOUND): boolean {
    const context = this.context;
    if (context === null || context.state !== "running") return false;
    try {
      const start = context.currentTime;
      for (const [hz, at, sec, wave] of SOUNDS[name] as readonly Tone[]) {
        const tone = context.createOscillator();
        const level = context.createGain();
        const peak = wave === "square" ? PEAK_SQUARE : PEAK;
        tone.type = wave ?? "sine";
        tone.frequency.value = hz;
        level.gain.setValueAtTime(0.0001, start + at);
        level.gain.exponentialRampToValueAtTime(peak, start + at + 0.02);
        level.gain.exponentialRampToValueAtTime(0.0001, start + at + sec);
        tone.connect(level);
        level.connect(context.destination);
        tone.start(start + at);
        tone.stop(start + at + sec + 0.05);
      }
      return true;
    } catch {
      return false;
    }
  }
}

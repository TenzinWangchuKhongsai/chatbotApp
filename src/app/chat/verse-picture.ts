import { SYMBOLS } from '../symbols';

/** What stands on the picture. */
export interface VersePicture {
  perspective: string;
  scripture: string;
  language: string;          // Of the scripture
  direction: string;
  meaning: string;           // Its translation. Empty if the scripture is in English already.
  meaningDirection: string;
  place: string;             // "Bhagavad Gita 2:47"
  proof: string;             // "Exact text, translated by ..."
  site: string;
}

// 4:5 is the tallest shape that WhatsApp and Instagram show without cutting it
const WIDTH = 1080;
const HEIGHT = 1350;
const MIDDLE = WIDTH / 2;

// The dark look of the app, in theme/variables.scss
export const NIGHT = '#0D1530';
export const GOLD = '#D9A441';
export const GOLD_TEXT = '#E9C06A';
const SCRIPTURE = '#F3DDA4';
export const TEXT = '#ECE7DA';
export const DIM = '#A6AABF';
export const INK_LINE = 'rgb(126 146 214 / 0.6)';

export const BOOK = "'Tiro', 'Frank Ruhl Libre', Georgia, serif";
export const PLAIN = "system-ui, 'Segoe UI', Roboto, 'Noto Sans', sans-serif";

/** Size of the scripture and distance of its lines. Arabic and Hebrew letters look smaller than others. */
const SIZES: Record<string, [number, number]> = { ar: [74, 2], he: [70, 1.5], sa: [62, 1.55], pa: [60, 1.55] };

interface Block {
  text: string;
  family: string;
  size: number;
  spacing: number;
  color: string;
  direction: string;
  before: number;  // Room above it
}

/** Breaks a text into lines of about the same length. */
export function wrap(measure: (text: string) => number, text: string, width: number): string[] {
  const breakAt = (limit: number) => text.split('\n').flatMap(paragraph => {
    const lines: string[] = [];
    for (const word of paragraph.split(' ')) {
      const longer = lines.length ? `${lines[lines.length - 1]} ${word}` : word;
      if (lines.length && measure(longer) <= limit) lines[lines.length - 1] = longer;
      else lines.push(word);
    }
    return lines;
  });

  let lines = breakAt(width);
  for (let limit = width * 0.95; limit > width * 0.5; limit -= width * 0.05) {
    const narrower = breakAt(limit);
    if (narrower.length > lines.length) break;
    lines = narrower;
  }
  return lines;
}

/** Draws a verse in the gold frame of the app, as a picture to share. */
export async function drawVerse(verse: VersePicture): Promise<Blob> {
  const [size, spacing] = SIZES[verse.language] ?? [58, 1.45];
  const blocks: Block[] = [
    { text: verse.scripture, family: verse.language === 'ar' ? "'Amiri Quran', serif" : BOOK, size, spacing, color: SCRIPTURE, direction: verse.direction, before: 0 },
    { text: verse.meaning, family: PLAIN, size: 38, spacing: 1.5, color: TEXT, direction: verse.meaningDirection, before: 44 },
    { text: verse.place, family: BOOK, size: 36, spacing: 1.4, color: GOLD_TEXT, direction: verse.meaningDirection, before: 48 },
    { text: verse.proof, family: PLAIN, size: 24, spacing: 1.4, color: DIM, direction: verse.meaningDirection, before: 6 },
  ].filter(block => block.text);
  await Promise.all(blocks.map(block => document.fonts.load(`${block.size}px ${block.family}`, block.text)));

  const canvas = document.createElement('canvas');
  canvas.width = WIDTH;
  canvas.height = HEIGHT;
  const ctx = canvas.getContext('2d')!;
  ctx.textAlign = 'center';
  ctx.fillStyle = NIGHT;
  ctx.fillRect(0, 0, WIDTH, HEIGHT);
  drawFrame(ctx, verse.perspective);

  // As large as it fits
  const top = 210, room = 890;
  for (let scale = 1; ; scale -= 0.04) {
    const set = blocks.map(block => {
      ctx.font = `${block.size * scale}px ${block.family}`;
      const lines = wrap(text => ctx.measureText(text).width, block.text, 800);
      return { ...block, lines, font: ctx.font, line: block.size * block.spacing * scale, before: block.before * scale };
    });
    const height = set.reduce((sum, block) => sum + block.before + block.lines.length * block.line, 0);
    if (height > room && scale > 0.3) continue;

    let y = top + Math.max(0, (room - height) / 2);
    for (const block of set) {
      y += block.before;
      ctx.font = block.font;
      ctx.fillStyle = block.color;
      ctx.direction = block.direction as CanvasDirection;
      for (const line of block.lines) {
        ctx.fillText(line, MIDDLE, y + block.line * 0.68);
        y += block.line;
      }
    }
    break;
  }

  ctx.direction = 'ltr';
  ctx.fillStyle = GOLD_TEXT;
  ctx.font = `36px ${BOOK}`;
  ctx.fillText('Padho Aur Shikho', MIDDLE, 1254);
  ctx.fillStyle = DIM;
  ctx.font = `26px ${PLAIN}`;
  ctx.fillText(verse.site, MIDDLE, 1294);

  return toPicture(canvas);
}

export function toPicture(canvas: HTMLCanvasElement): Promise<Blob> {
  return new Promise((done, failed) =>
    canvas.toBlob(blob => blob ? done(blob) : failed(new Error('The browser made no picture')), 'image/png'));
}

/** A band of gold between two thin lines, with the symbol of the tradition in the middle of its upper edge. */
function drawFrame(ctx: CanvasRenderingContext2D, perspective: string) {
  const line = (inset: number, width: number, color: string) => {
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.strokeRect(60 + inset, 110 + inset, WIDTH - 2 * (60 + inset), 1070 - 2 * inset);
  };
  line(0, 2, INK_LINE);
  line(11, 8, GOLD);
  line(22, 2, INK_LINE);

  ctx.save();
  ctx.translate(MIDDLE, 121);
  ctx.rotate(Math.PI / 4);
  ctx.fillRect(-42, -42, 84, 84);
  ctx.strokeStyle = GOLD;
  ctx.lineWidth = 6;
  ctx.strokeRect(-42, -42, 84, 84);
  ctx.restore();

  ctx.save();
  ctx.translate(MIDDLE - 30, 121 - 30);
  ctx.scale(2.5, 2.5);
  ctx.fillStyle = ctx.strokeStyle = GOLD_TEXT;
  ctx.lineWidth = 1.5;
  ctx.fill(new Path2D(SYMBOLS[perspective].shape));
  ctx.stroke(new Path2D(SYMBOLS[perspective].lines));
  ctx.restore();
}

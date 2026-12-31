import { SYMBOLS } from '../symbols';
import { BOOK, DIM, GOLD, GOLD_TEXT, INK_LINE, NIGHT, PLAIN, TEXT, toPicture, wrap } from './verse-picture';

/** What stands on the picture. */
export interface ComparisonPicture {
  question: string;
  sayings: { id: string; name: string; headline: string }[];  // Two to four
  more: string;       // "Read the whole answer:"
  site: string;
  direction: string;
}

// 9:16, the shape of a WhatsApp status and an Instagram story
const WIDTH = 1080;
const HEIGHT = 1920;
const EDGE = 96;
// Both apps lay their own buttons over the top and the bottom
const TOP = 250;
const BOTTOM = 1600;

/** Draws what several traditions say to one question, as a picture for a status. */
export async function drawComparison(picture: ComparisonPicture): Promise<Blob> {
  const { question, sayings, direction } = picture;
  await Promise.all([question, ...sayings.map(s => s.headline)].map(text => document.fonts.load(`40px ${BOOK}`, text)));

  const canvas = document.createElement('canvas');
  canvas.width = WIDTH;
  canvas.height = HEIGHT;
  const ctx = canvas.getContext('2d')!;
  ctx.fillStyle = NIGHT;
  ctx.fillRect(0, 0, WIDTH, HEIGHT);

  // The gold band of the app runs around the whole picture
  for (const [inset, width, color] of [[36, 2, INK_LINE], [47, 8, GOLD], [58, 2, INK_LINE]] as const) {
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.strokeRect(inset, inset, WIDTH - 2 * inset, HEIGHT - 2 * inset);
  }

  const rtl = direction === 'rtl';
  const start = rtl ? WIDTH - EDGE : EDGE;
  const inside = rtl ? start - 104 : start + 104;  // beside the symbols
  const measure = (font: string) => (text: string) => {
    ctx.font = font;
    return ctx.measureText(text).width;
  };
  ctx.textAlign = rtl ? 'right' : 'left';
  ctx.direction = direction as CanvasDirection;

  // As large as it fits
  for (let scale = 1.15; ; scale -= 0.04) {
    const title = `${76 * scale}px ${BOOK}`, name = `${32 * scale}px ${PLAIN}`, saying = `${46 * scale}px ${BOOK}`;
    const titleLines = wrap(measure(title), question, WIDTH - 2 * EDGE);
    const rows = sayings.map(s => ({ ...s, lines: wrap(measure(saying), s.headline, WIDTH - 2 * EDGE - 104) }));
    const gap = 58 * scale;
    const height = titleLines.length * 98 * scale + rows.reduce((sum, r) => sum + 2 * gap + 50 * scale + r.lines.length * 66 * scale, 0);
    if (height > BOTTOM - TOP && scale > 0.3) continue;

    let y = TOP + Math.max(0, (BOTTOM - TOP - height) / 2);
    ctx.font = title;
    ctx.fillStyle = TEXT;
    for (const line of titleLines) {
      ctx.fillText(line, start, y + 72 * scale);
      y += 98 * scale;
    }
    for (const row of rows) {
      y += gap;
      ctx.strokeStyle = INK_LINE;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(EDGE, y);
      ctx.lineTo(WIDTH - EDGE, y);
      ctx.stroke();
      y += gap;
      drawSymbol(ctx, row.id, rtl ? start - 66 : start, y, 2.75);
      ctx.font = name;
      ctx.fillStyle = DIM;
      ctx.fillText(row.name, inside, y + 30 * scale);
      y += 50 * scale;
      ctx.font = saying;
      ctx.fillStyle = GOLD_TEXT;
      for (const line of row.lines) {
        ctx.fillText(line, inside, y + 44 * scale);
        y += 66 * scale;
      }
    }
    break;
  }

  ctx.textAlign = 'center';
  ctx.fillStyle = DIM;
  ctx.font = `30px ${PLAIN}`;
  ctx.fillText(picture.more, WIDTH / 2, 1690);
  ctx.direction = 'ltr';
  ctx.fillStyle = GOLD_TEXT;
  ctx.font = `42px ${BOOK}`;
  ctx.fillText(`Padho Aur Shikho, ${picture.site}`, WIDTH / 2, 1748);
  return toPicture(canvas);
}

function drawSymbol(ctx: CanvasRenderingContext2D, id: string, x: number, y: number, scale: number) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(scale, scale);
  ctx.fillStyle = ctx.strokeStyle = GOLD_TEXT;
  ctx.lineWidth = 1.5;
  ctx.fill(new Path2D(SYMBOLS[id].shape));
  ctx.stroke(new Path2D(SYMBOLS[id].lines));
  ctx.restore();
}

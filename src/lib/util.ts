import { SITE } from './site';

export const slugify = (s: string) =>
  s
    .toLowerCase()
    .normalize('NFKD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/&/g, ' and ')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');

type LinkBook = { asin?: string; title: string; author: string; linkType: 'attribution' | 'associates'; attributionUrl?: string };

const tagReady = () => !!SITE.associatesTag && !/REPLACE/.test(SITE.associatesTag);

/**
 * Amazon link for a book. Team titles use their Attribution URL once it exists.
 * Everyone else gets the Associates tag once the account is approved.
 * With no ASIN, the link is a Kindle-store search for title + author.
 */
export function amazonUrl(b: LinkBook): string {
  if (b.linkType === 'attribution' && b.attributionUrl) return b.attributionUrl;
  const q = new URLSearchParams();
  let base: string;
  if (b.asin) base = `https://www.amazon.com/dp/${encodeURIComponent(b.asin)}`;
  else { base = 'https://www.amazon.com/s'; q.set('k', `${b.title} ${b.author}`); q.set('i', 'digital-text'); }
  if (b.linkType === 'associates' && tagReady()) q.set('tag', SITE.associatesTag);
  const qs = q.toString();
  return qs ? `${base}?${qs}` : base;
}

export function pinterestSaveUrl(pageUrl: string, imageUrl: string, description: string) {
  const q = new URLSearchParams({ url: pageUrl, media: imageUrl, description });
  return `https://www.pinterest.com/pin/create/button/?${q.toString()}`;
}

export function formatMonthYear(d: Date) {
  return d.toLocaleDateString('en-US', { month: 'long', year: 'numeric', timeZone: 'UTC' });
}

export function readMinutes(words: number) {
  return Math.max(2, Math.round(words / 220));
}
